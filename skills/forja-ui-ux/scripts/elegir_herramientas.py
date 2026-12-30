#!/usr/bin/env python3
"""Del catálogo completo (assets/herramientas.json) al subconjunto que sirve a un proyecto. Solo lee.

Uso:
  elegir_herramientas.py --necesidades            lista lo que se puede pedir
  elegir_herramientas.py perfil.json [PROYECTO]   propone el subconjunto (Markdown)

perfil.json:
  {"producto": "dashboard|app|landing|portafolio|ia|contenido",
   "necesita": ["tablas", "graficos", ...],
   "comercial": true, "puede_pagar": false,
   "tailwind": true,            (se deduce del proyecto si se omite)
   "terminal": true,            (¿se pueden instalar skills y MCP?)
   "ya_disponible": ["impeccable"], "no_quiere": ["gsap"], "elige": ["evilcharts"]}

Propone; no instala nada. La decisión es del usuario.
"""
import json
import re
import sys
from pathlib import Path

CAT = Path(__file__).resolve().parent.parent / "assets" / "herramientas.json"
PRODUCTOS = ("dashboard", "app", "landing", "portafolio", "ia", "contenido")
TOPES = {"libreria": 3, "skill": 3, "mcp": 2}
SIEMPRE = ["base", "iconos", "movimiento", "accesibilidad", "coherencia"]
DEDUCE = {"dashboard": ["tablas", "formularios"], "app": ["formularios"], "ia": ["chat-ia"], "landing": [], "portafolio": [], "contenido": []}
OTRAS_BASES = {"@mui/material": "MUI", "@mantine/core": "Mantine", "antd": "Ant Design", "@chakra-ui/react": "Chakra UI", "@heroui/react": "HeroUI",
               "primereact": "PrimeReact", "react-bootstrap": "React Bootstrap", "@fluentui/react-components": "Fluent UI", "@carbon/react": "Carbon"}
NOMBRE_TIPO = {"base": "Base", "libreria": "Librería", "iconos": "Iconos", "movimiento": "Movimiento", "graficos": "Gráficos", "skill": "Skill", "mcp": "MCP", "herramienta": "Herramienta"}


def salir(m):
    sys.exit("Error: " + m)


def del_proyecto(raiz):
    """Paquetes instalados, si hay Tailwind y versión mayor de React, sin node_modules."""
    deps, archivos = {}, set()
    for p in [raiz / "package.json", *raiz.glob("*/package.json"), *raiz.glob("*/*/package.json")]:
        if p.is_file() and "node_modules" not in p.parts:
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue
            deps.update({**d.get("devDependencies", {}), **d.get("dependencies", {})})
            archivos |= {x.name for x in p.parent.iterdir() if x.is_file()}
    m = re.search(r"\d+", str(deps.get("react", "")))
    return deps, archivos, int(m.group()) if m else None


def main():
    a = [x for x in sys.argv[1:]]
    datos = json.loads(CAT.read_text(encoding="utf-8"))
    N, T = datos["necesidades"], datos["herramientas"]
    if not a or a[0] in ("-h", "--help"):
        return print(__doc__)
    if a[0] == "--necesidades":
        return print("\n".join(f"{k:24} {v}" for k, v in N.items()))
    try:
        P = json.loads(Path(a[0]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        salir(f"no pude leer {a[0]}: {e}")
    prod = P.get("producto")
    if prod not in PRODUCTOS:
        salir("producto debe ser uno de: " + ", ".join(PRODUCTOS))
    pedidas = P.get("necesita", [])
    malas = [n for n in pedidas if n not in N]
    if malas:
        salir(f'no conozco: {", ".join(malas)}. Mira --necesidades')
    por_id = {t["id"]: t for t in T}
    for k in ("ya_disponible", "no_quiere", "elige"):
        x = [i for i in P.get(k, []) if i not in por_id]
        if x:
            salir(f'{k}: no están en el catálogo: {", ".join(x)}')
    raiz = Path(a[1]) if len(a) > 1 else None
    if raiz and not raiz.is_dir():
        salir(f"no existe la carpeta {raiz}")
    deps, archivos, react = del_proyecto(raiz) if raiz else ({}, set(), None)
    tailwind = P.get("tailwind", ("tailwindcss" in deps) if deps else True)
    comercial, paga, terminal = P.get("comercial", True), P.get("puede_pagar", False), P.get("terminal", True)
    tiene = {t["id"] for t in T if set(t.get("paquetes", [])) & set(deps) or t.get("archivo") in archivos} | set(P.get("ya_disponible", []))
    elige, no = set(P.get("elige", [])), set(P.get("no_quiere", []))
    otra = next((n for k, n in OTRAS_BASES.items() if k in deps), None)
    if otra:  # el proyecto ya tiene base: se respeta aunque no esté en el catálogo
        t = {"id": "base-existente", "nombre": otra + " (existente)", "tipo": "base", "cubre": ["base", "formularios", "tablas", "avisos", "fechas"], "licencia": "Ver proyecto", "instala": "", "fuente": ""}
        T.insert(0, t)
        por_id[t["id"]] = t
        tiene.add(t["id"])
    elegidas, descartes = [], {}

    def motivo(t):
        """Por qué no sirve aquí, o None."""
        if t["id"] in no:
            return "el usuario no la quiere"
        if t["id"] in tiene:
            return None
        if t["tipo"] == "base" and t["id"] not in elige and any(por_id[i]["tipo"] == "base" for i in tiene):
            return "el proyecto ya tiene una base"
        if t.get("tailwind") and not tailwind:
            return "exige Tailwind"
        if t.get("react") and react and react < t["react"]:
            return f'exige React {t["react"]} y el proyecto usa {react}'
        if t.get("framework") == "next" and deps and "next" not in deps:
            return "es para Next.js"
        if t.get("comercial") == "confirmar":
            return "licencia sin confirmar"
        if comercial and t.get("comercial") == "pago" and not paga:
            return "el uso comercial es de pago"
        if t.get("costo") and not paga:
            return "es de pago"
        if t["tipo"] in ("skill", "mcp") and not terminal:
            return "este entorno no permite instalarla"
        if "con" in t and not set(t["con"]) & ({e["id"] for e in elegidas} | tiene):
            return "necesita " + " o ".join(t["con"])
        if "pide" in t and not set(t["pide"]) & ({e["id"] for e in elegidas} | tiene):
            return "necesita " + " o ".join(t["pide"])
        return None

    def orden(t):
        """Menor es mejor: elegida, ya instalada, ya en el conjunto, hecha para este producto, preferencia."""
        return (t["id"] not in elige, t["id"] not in tiene, t not in elegidas, prod not in t.get("para", [prod]) or 0, t.get("orden", 0))

    needs = list(dict.fromkeys(SIEMPRE + DEDUCE[prod] + pedidas))
    filas, sin, luego = [], [], []
    for n in needs:
        cand = [t for t in T if n in t["cubre"]]
        utiles = []
        for t in cand:
            m = motivo(t)
            if m:
                descartes.setdefault(t["id"], m)
            else:
                utiles.append(t)
        utiles.sort(key=orden)
        if not utiles:
            sin.append(n)
            continue
        t = utiles[0]
        nueva = t not in elegidas and t["id"] not in tiene
        usados = sum(1 for e in elegidas if e["tipo"] == t["tipo"] and e["id"] not in tiene)
        if nueva and t["id"] not in elige and usados >= TOPES.get(t["tipo"], 99):
            luego.append((n, t))
            continue
        if t not in elegidas:
            elegidas.append(t)
        razon = ("elegida por el usuario" if t["id"] in elige else "ya está en el proyecto" if t["id"] in tiene else
                 "cubre también otra necesidad" if not nueva else f'pensada para {prod}' if prod in t.get("para", []) else "opción por defecto")
        filas.append((n, t, razon, [x["nombre"] for x in utiles[1:3]]))

    print(f"# Caja de herramientas propuesta\n\nProducto: {prod}. {'Comercial' if comercial else 'Personal'}, {'puede pagar licencias' if paga else 'sin pagar licencias'}. "
          f"Tailwind: {'sí' if tailwind else 'no'}. Catálogo: {len(T)} herramientas, verificado el {datos['verificado']}.\n")
    print("| Necesidad | Propuesta | Por qué | Alternativas |\n|---|---|---|---|")
    for n, t, r, alt in filas:
        print(f'| {N[n]} | **{t["nombre"]}** | {r} | {", ".join(alt) or "—"} |')
    if sin:
        print("\n**Sin opción que cumpla:** " + "; ".join(f'{N[n]} ({"; ".join(sorted({por_id[t["id"]]["nombre"] + ": " + descartes[t["id"]] for t in T if n in t["cubre"]}))})' for n in sin) + ". Decide el usuario.")
    if luego:
        print("\n**Dejar para después** (se llegó al máximo de su tipo): " + "; ".join(f'{t["nombre"]} para {N[n].lower()}' for n, t in luego) + ".")
    nuevas = [t for t in elegidas if t["id"] not in tiene]
    print("\n## Qué se agregaría\n\n| Herramienta | Tipo | Licencia | Instalación | Ojo con |\n|---|---|---|---|---|")
    for t in nuevas:
        print(f'| [{t["nombre"]}]({t["fuente"]}) | {NOMBRE_TIPO[t["tipo"]]} | {t["licencia"]} | `{t["instala"]}` | {t.get("nota", "")} |')
    if descartes:
        print("\n## Descartadas\n" + "\n".join(f'- {por_id[i]["nombre"]}: {m}' for i, m in sorted(descartes.items()) if por_id[i] not in elegidas))
    g = [t for t in elegidas if t["tipo"] == "graficos"]
    if g:
        print("\nGráficos: Highcharts o EvilCharts, a elección del usuario. Confírmalo aunque aquí aparezca una.")


if __name__ == "__main__":
    main()
