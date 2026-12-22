// Diagnóstico de MongoDB 5.0+. Solo lectura.
// Sintaxis revisada; no ejecutado contra un servidor.
// Uso: mongosh "$MONGODB_URI" --quiet --file mongodb.js
// No imprime documentos: solo tamaños, índices y nombres de campos con sus tipos.
// Lee una muestra de 200 documentos por colección para detectar tipos mezclados.
const seccion = (t) => print(`\n== ${t}`);
const intentar = (f) => { try { return f(); } catch (e) { print(`  sin acceso: ${e.codeName || e.message}`); return null; } };
const mb = (b) => Math.round((b || 0) / 10485.76) / 100;

seccion("1. Servidor");
print(`version ${db.version()} · base ${db.getName()}`);
const hola = intentar(() => db.hello());
if (hola) print(hola.setName ? `conjunto de réplicas ${hola.setName}, ${(hola.hosts || []).length} miembros` : hola.msg === "isdbgrid" ? "clúster fragmentado" : "nodo único: sin alta disponibilidad ni transacciones");

const infos = db.getCollectionInfos({ type: { $in: ["collection", "timeseries"] } }).filter((c) => !c.name.startsWith("system."));

seccion("2. Colecciones");
for (const c of infos) {
  const s = intentar(() => db.getCollection(c.name).stats());
  if (!s) continue;
  print(`${c.name}: tipo=${c.type} docs=${s.count ?? "n/d"} datosMB=${mb(s.size)} discoMB=${mb(s.storageSize)} indicesMB=${mb(s.totalIndexSize)} promedioB=${Math.round(s.avgObjSize || 0)} validacion=${Boolean(c.options && c.options.validator)}`);
}

seccion("3. Índices y uso desde el arranque de este nodo (revisa también los secundarios)");
for (const c of infos) {
  const usos = intentar(() => db.getCollection(c.name).aggregate([{ $indexStats: {} }]).toArray());
  for (const i of usos || []) print(`${c.name}.${i.name}: ${JSON.stringify(i.key)} usos=${i.accesses.ops} desde=${i.accesses.since.toISOString()}`);
}

seccion("4. Campos con tipos mezclados y arreglos largos, en la muestra");
for (const c of infos.filter((x) => x.type === "collection")) {
  const r = intentar(() => db.getCollection(c.name).aggregate([
    { $sample: { size: 200 } },
    { $project: { campos: { $objectToArray: "$$ROOT" } } },
    { $unwind: "$campos" },
    { $group: { _id: "$campos.k", tipos: { $addToSet: { $type: "$campos.v" } },
        maxArreglo: { $max: { $cond: [{ $isArray: "$campos.v" }, { $size: { $cond: [{ $isArray: "$campos.v" }, "$campos.v", []] } }, 0] } } } },
  ], { maxTimeMS: 30000 }).toArray());
  for (const f of r || []) {
    const tipos = f.tipos.filter((t) => t !== "null");
    if (tipos.length > 1) print(`${c.name}.${f._id}: tipos ${tipos.join(", ")}`);
    if (f.maxArreglo > 100) print(`${c.name}.${f._id}: arreglo de hasta ${f.maxArreglo} elementos`);
  }
}

seccion("5. Perfilador");
const p = intentar(() => db.getProfilingStatus());
if (p) print(`nivel=${p.was} umbralMs=${p.slowms}`);

seccion("6. Operaciones de más de 5 s en curso");
const ops = intentar(() => db.getSiblingDB("admin").aggregate([{ $currentOp: {} }, { $match: { active: true, secs_running: { $gt: 5 }, ns: { $ne: "" } } }]).toArray());
for (const o of ops || []) print(`${o.opid} ${o.op} ${o.ns} ${o.secs_running}s ${o.planSummary || ""}`);
