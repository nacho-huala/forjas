# Express

Pieza base: `assets/codigo/javascript/borde.mjs` y `express_base.mjs`, probadas con Express 5.3. Express no opina: la estructura, la validación y la seguridad las pones tú.

## Express 5 frente a 4
- Los rechazos de handlers `async` llegan solos al manejador de errores. Ya no hace falta `express-async-errors`.
- Comodines con nombre: `/*ruta`. Sin expresiones regulares en texto. Opcional: `/{:id}`.
- `req.query` es de solo lectura; los middlewares que lo reescriben fallan, entre ellos `express-mongo-sanitize`.
- `req.body` es `undefined` sin lector de cuerpo.
- Migración: `npx codemod@latest @expressjs/v5-migration-recipe`, y pruebas.

## Orden de middlewares
Identificador → cabeceras → salud → origen (CSRF) → plazo → límite por IP → cuerpo → sesión → rutas → 404 → errores.

El límite por IP va **antes** de leer el cuerpo, y la firma de webhooks necesita el cuerpo **crudo**: esa ruta usa `express.raw({ type: "application/json" })` antes del lector general.

## Estructura
`src/pedidos/` con `rutas`, `servicio`, `datos`, `esquemas`. La ruta valida y responde; el servicio no conoce `req` ni `res`. Dependencias por parámetro (`crearServicioPedidos({ db, cola })`), sin contenedor. Si el proyecto pide módulos, inyección y convenciones, eso es NestJS.

## Rutas con acceso y validación obligatorios
```js
export function registrar(app, { cargarUsuario }) {
  /** acceso: "publico" o el permiso exigido. esquemas: { body, params, query } de Zod u otro Standard Schema. */
  return function ruta(metodo, camino, { acceso, esquemas = {}, antes = [] }, manejar) {
    if (!acceso) throw new Error(`${metodo.toUpperCase()} ${camino}: falta declarar acceso`);
    app[metodo](camino, ...antes, async (req, res) => {
      const usuario = acceso === "publico" ? null : await cargarUsuario(req);
      if (acceso !== "publico") {
        if (!usuario) throw Object.assign(new Error(), { status: 401, publico: "Inicia sesión" });
        if (!usuario.permisos.has(acceso)) throw Object.assign(new Error(), { status: 403, publico: "Sin permiso" });
      }
      const datos = {};
      for (const [parte, esquema] of Object.entries(esquemas)) {
        const r = await esquema["~standard"].validate(req[parte]);
        if (r.issues) {
          const detalles = r.issues.map((i) => ({ campo: [parte, ...(i.path ?? [])].map((p) => p?.key ?? p).join("."), mensaje: i.message }));
          throw Object.assign(new Error(), { status: 422, publico: "Datos no válidos", detalles });
        }
        datos[parte] = r.value;
      }
      const salida = await manejar({ usuario, ...datos, senal: req.senal, req, res });
      if (!res.headersSent) salida === undefined ? res.status(204).end() : res.json(salida);
    });
  };
}
```
Una ruta sin acceso declarado impide arrancar: se detecta antes del despliegue. Falta el nivel de objeto: el servicio recibe `usuario` y filtra por organización.

## Detalles que fallan
- `trust proxy` con el **número** de proxies. `true` deja falsificar la IP y evitar el límite.
- El plazo responde 503, pero tu código sigue: pasa `senal` a `fetch`, y `statement_timeout` a la base.
- `express-session` trae un almacén en memoria **no apto para producción**: usa uno compartido, `saveUninitialized: false`, `resave: false`, y `req.session.regenerate()` al iniciar sesión.
- `cors()` sin opciones permite cualquier origen.
- Actualizar con `Object.entries(req.body)` armando `SET ${clave} = …` permite inyección en el **nombre** de la columna. Lista fija.
- `keepAliveTimeout` mayor que el del balanceador, o habrá 502 esporádicos.
- `res.json({ error: err.message })` filtra internos.

## Al auditar
- [ ] Orden de middlewares; rutas registradas antes de la autenticación
- [ ] `trust proxy`, `cors`, `helmet`
- [ ] `req.body` sin esquema; `...req.body` hacia la base
- [ ] Sesión en memoria
- [ ] Promesas sin esperar; `catch` vacíos
- [ ] Cierre ordenado y límites del servidor HTTP
