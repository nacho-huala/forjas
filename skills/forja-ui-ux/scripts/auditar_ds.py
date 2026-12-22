#!/usr/bin/env python3
"""Audita la UI de un proyecto web: valores literales, HTML crudo, movimiento,
foco, áreas de impacto, tipografía, campos y librerías de gráficos. Solo lee; no modifica nada.

Uso: auditar_ds.py PROYECTO [--ds CARPETA] [--ruta SUBRUTA] [--md F] [--json F]
Es un detector por texto: cada hallazgo se confirma leyendo el archivo.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

IGNORAR = {"node_modules", ".git", ".next", "dist", "build", "out", "coverage", ".turbo",
           ".vercel", ".cache", "storybook-static", ".impeccable", "audit", "public",
           "__snapshots__", "vendor", ".claude", ".agents"}
JSX = {".tsx", ".jsx"}
CODIGO = JSX | {".ts", ".js", ".mjs"}
ESTILO = {".css", ".scss", ".sass", ".less"}
CANDIDATAS = ["design_system", "design-system", "src/design_system", "src/design-system",
              "packages/ui", "packages/design-system", "src/components/ui", "components/ui",
              "app/components/ui"]
SEV = {"alta": 0, "media": 1, "baja": 2}

REGLAS = {
    "foco-eliminado": ("media", "Quita el outline sin alternativa en el archivo; grave si el elemento recibe foco"),
    "area-critica": ("alta", "Control de menos de 24 px sin área ampliada"),
    "grafico-no-permitido": ("alta", "Gráficos fuera de Highcharts o EvilCharts"),
    "sin-movimiento-reducido": ("alta", "Hay animación y el proyecto no contempla prefers-reduced-motion"),
    "zoom-bloqueado": ("alta", "La página impide ampliar el texto (WCAG 1.4.4)"),
    "texto-solo-vw": ("alta", "Tamaño en vw sin rem: no crece con el zoom del usuario"),
    "pegar-bloqueado": ("alta", "Impide pegar: rompe gestores de contraseñas (WCAG 3.3.8)"),
    "campo-sin-nombre": ("media", "Campo que solo tiene placeholder: la pista desaparece al escribir"),
    "texto-en-px": ("media", "font-size en px: ignora el tamaño de letra que eligió el usuario"),
    "texto-diminuto": ("media", "Texto de menos de 12 px"),
    "interlineado-fijo": ("media", "line-height con unidad: se hereda fijo y corta textos grandes"),
    "fuente-de-terceros": ("media", "Fuente cargada desde otro dominio: más lenta y expone al visitante"),
    "fuente-sin-display": ("media", "@font-face sin font-display: el texto puede quedar invisible"),
    "demasiados-tamanos": ("media", "Más de 10 tamaños de texto distintos: no hay escala"),
    "tracking-en-px": ("baja", "letter-spacing en px: solo sirve para un tamaño; usa em"),
    "texto-justificado": ("baja", "Justificado: abre huecos entre palabras en columnas angostas"),
    "color-literal": ("media", "Color literal en vez de token"),
    "html-crudo": ("media", "Etiqueta nativa fuera del sistema"),
    "anima-layout": ("media", "Anima ancho, alto o posición: recalcula la página en cada cuadro"),
    "gsap-sin-limpieza": ("media", "GSAP en React sin useGSAP, context ni revert: deja disparadores vivos al navegar"),
    "router-congelado": ("media", "Usa un archivo interno de Next para animar rutas: se rompe al actualizar; usa ViewTransition"),
    "varias-librerias-de-movimiento": ("media", "Más de una librería de animación en el proyecto"),
    "transition-all": ("media", "transition: all anima propiedades no previstas"),
    "area-pequena": ("media", "Control de 24 a 39 px sin área ampliada"),
    "use-client-en-ruta": ("media", "'use client' en una page o layout completa"),
    "estilo-inline": ("media", "style={{ }} con valores fijos"),
    "paleta-tailwind": ("baja", "Color de la paleta de Tailwind en vez de token semántico"),
    "tw-arbitrario": ("baja", "Valor arbitrario de Tailwind"),
    "movimiento-literal": ("baja", "Duración o curva literal en vez de token"),
}

LIBS_GRAFICOS = (r"recharts|echarts(?:-for-react)?|chart\.js|react-chartjs-2|d3|@nivo/[\w-]+|victory|"
                 r"@visx/[\w-]+|(?:react-)?apexcharts|@tremor/react|plotly\.js|react-plotly\.js|"
                 r"lightweight-charts|@mui/x-charts|@astryxdesign/charts")
RE_GRAF = re.compile(r"""(?:from\s+|import\s+|require\(\s*|import\(\s*)["'](%s)(?:/[^"']*)?["']""" % LIBS_GRAFICOS)
RE_HEX = re.compile(r"(?<![\w&/#-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
RE_FUNC = re.compile(r"\b(?:rgba?|hsla?|oklch|oklab|lch|lab)\((?!\s*(?:var\(|from\b))[^)]*\d[^)]*\)")
RE_CRUDO = re.compile(r"<(button|input|select|textarea|table|dialog|label)(?=[\s>/])")
RE_INLINE = re.compile(r"style=\{\{(.*?)\}\}", re.S)
RE_TWARB = re.compile(
    r"(?<![\w-])(?:p[xytrbl]?|m[xytrbl]?|gap(?:-[xy])?|space-[xy]|text|bg|border|rounded(?:-\w+)?|shadow|"
    r"leading|tracking|ring|fill|stroke|from|to|via)-\[(?!var\(|--|length:var|color:var)[^\]\s]+\]")
RE_TWPAL = re.compile(
    r"(?<![\w-])(?:bg|text|border|ring|fill|stroke|from|to|via|divide|outline|decoration|accent|caret|shadow)-"
    r"(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|"
    r"violet|purple|fuchsia|pink|rose)-\d{2,3}\b")
RE_TALL = re.compile(r"transition(?:-property)?\s*:\s*all\b|(?<![\w-])transition-all(?![\w-])")
RE_MOVTW = re.compile(r"(?<![\w-])(?:duration|delay)-(?:\d+|\[(?!var\()[^\]]+\])")
RE_MOVCSS = re.compile(r"(?:transition|animation)(?:-duration|-delay)?\s*:\s*[^;{}]*?(?<![\w.-])\d*\.?\d+m?s\b")
RE_MOVJS = re.compile(r"\b(?:duration|staggerChildren|delayChildren)\s*:\s*0?\.\d+")
RE_BEZIER = re.compile(r"cubic-bezier\(")
RE_SINFOCO = re.compile(r"outline\s*:\s*(?:none|0)\b|(?<![\w-])outline-(?:none|hidden)(?![\w-])")
RE_FOCO = re.compile(r"focus-visible|focus-within|focus:(?:ring|outline|border)|:focus\b|data-\[?focus")
RE_ANIMA = re.compile(r"@keyframes|\banimation\s*:|\bwhile(?:Tap|Hover|InView)=|<motion\.|(?<![\w-])animate-[\w\[]|"
                      r"transition[^;\n]*transform|transition-transform")
RE_REDUCE = re.compile(r"prefers-reduced-motion|useReducedMotion|reducedMotion|motion-reduce:|motion-safe:")
RE_CONTROL = re.compile(r"<(?:button|IconButton|Button)\b((?:[^>\"'{]|\"[^\"]*\"|'[^']*'|\{[^{}]*\})*)>", re.S)
RE_TAM = re.compile(r"(?<![\w:-])(?:size|h)-(\d+(?:\.5)?)(?![\w./-])")
RE_VARDEF = re.compile(r"^\s*--[\w-]+\s*:")
RE_EXPORT = re.compile(r"export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class)\s+([A-Z]\w*)")
RE_EXPORTL = re.compile(r"export\s*\{([^}]*)\}")


RE_FSPX = re.compile(r"font-size\s*:\s*(\d*\.?\d+)px|(?<![\w-])text-\[(\d*\.?\d+)px\]|\bfontSize\s*:\s*[\"']?(\d*\.?\d+)(?:px)?[\"']?\s*[,}\n]")
RE_FSREM = re.compile(r"font-size\s*:\s*(\d*\.?\d+)rem|(?<![\w-])text-\[(\d*\.?\d+)rem\]")
RE_FSTW = re.compile(r"(?<![\w-])text-(xs|sm|base|lg|xl|[2-9]xl)(?![\w-])")
RE_FSVW = re.compile(r"(?:font-size\s*:\s*|text-\[|--text-[\w-]+\s*:\s*)([^;\]}]*\d(?:vw|vi|cqi|cqw)[^;\]}]*)")
RE_LH = re.compile(r"line-height\s*:\s*\d*\.?\d+(?:px|rem|em)\b|(?<![\w-])leading-\[\d*\.?\d+(?:px|rem|em)\]")
RE_TRPX = re.compile(r"letter-spacing\s*:\s*-?\d*\.?\d+px|(?<![\w-])tracking-\[-?\d*\.?\d+px\]")
RE_JUST = re.compile(r"text-align\s*:\s*justify|(?<![\w-])text-justify(?![\w-])")
RE_ZOOM = re.compile(r"user-scalable\s*=\s*(?:no|0)|maximum-scale\s*=\s*1(?:\.0+)?(?![\d.])|userScalable\s*:\s*false|maximumScale\s*:\s*1(?![\d.])")
RE_FTER = re.compile(r"fonts\.googleapis\.com|use\.typekit\.net|fonts\.bunny\.net|use\.fontawesome\.com")
RE_FACE = re.compile(r"@font-face\s*\{([^}]*)\}")
RE_PEGAR = re.compile(r"onPaste=\{\s*\(?[\w\s:.<>]*\)?\s*=>\s*\{?\s*\w+\.preventDefault\(\);?\s*\}")
RE_CAMPO = re.compile(r"<(?:input|textarea|Input|Textarea)\b((?:[^>\"'{]|\"[^\"]*\"|'[^']*'|\{(?:[^{}]|\{[^{}]*\})*\})*)>", re.S)


RE_LAYOUT = re.compile(r"transition(?:-property)?\s*:[^;{}]*(?<![\w-])(?:width|height|max-height|top|left|right|bottom|margin(?:-\w+)?|padding(?:-\w+)?)(?![\w-])[^;{}]*|"
                       r"(?<![\w-])transition-\[[^\]]*(?:width|height|top|left|right|bottom|margin|padding)[^\]]*\]")
RE_GSAP = re.compile(r"from\s+[\"']gsap(?:/[^\"']*)?[\"']")
RE_LIMPIA = re.compile(r"useGSAP|gsap\.context|\.revert\(|gsap\.matchMedia")


def tamanos_de(txt):
    """Tamaños de texto en px declarados en el archivo."""
    tw = {"xs": 12, "sm": 14, "base": 16, "lg": 18, "xl": 20, "2xl": 24, "3xl": 30, "4xl": 36, "5xl": 48, "6xl": 60, "7xl": 72, "8xl": 96, "9xl": 128}
    s = {float(next(filter(None, g))) for g in RE_FSPX.findall(txt)} | {float(next(filter(None, g))) * 16 for g in RE_FSREM.findall(txt)}
    return s | {float(tw[x]) for x in RE_FSTW.findall(txt)}


def sin_comentarios(txt, es_css):
    """Borra comentarios conservando saltos de línea, para no mover la numeración."""
    vacio = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    txt = re.sub(r"/\*.*?\*/", vacio, txt, flags=re.S)
    if not es_css:
        txt = re.sub(r"(?m)(?<![:\"'`\w/])//[^\n]*", vacio, txt)
    return txt


def archivos(raiz):
    for base, dirs, nombres in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR and not d.startswith("."))
        for n in sorted(nombres):
            ext = os.path.splitext(n)[1]
            if ext in CODIGO | ESTILO and not re.search(r"\.(test|spec|stories|d|min)\.\w+$", n):
                yield os.path.join(base, n)


def detectar_ds(raiz):
    for c in CANDIDATAS:
        if os.path.isdir(os.path.join(raiz, c)):
            return c
    return None


def modulo(rel):
    """Agrupa por ruta de Next.js o por carpeta."""
    partes = os.path.dirname(rel).replace(os.sep, "/").split("/")
    return "/".join(partes[:4]) or "."


def es_de_tokens(rel):
    return bool(re.search(r"(^|/)(tokens?|themes?)(/|[\w.-]*\.(ts|js|css|scss)$)|tailwind\.config", rel))


def revisar(rel, txt, en_ds):
    ext = os.path.splitext(rel)[1]
    css, jsx = ext in ESTILO, ext in JSX
    lineas = txt.split("\n")
    salida = []

    def linea(pos):
        return txt.count("\n", 0, pos) + 1

    def anotar(regla, n, muestra):
        salida.append({"regla": regla, "severidad": REGLAS[regla][0], "archivo": rel, "linea": n,
                       "muestra": re.sub(r"\s+", " ", muestra).strip()[:110], "en_ds": en_ds})

    tokens = es_de_tokens(rel)
    for n, l in enumerate(lineas, 1):
        definicion = css and RE_VARDEF.match(l)
        if not tokens and not definicion:
            for rx in (RE_HEX, RE_FUNC):
                for m in rx.finditer(l):
                    antes = l[max(0, m.start() - 12):m.start()]
                    if rx is RE_HEX and re.search(r"(href|to|id)=\{?[\"'`]$|url\($", antes):
                        continue
                    # Los arbitrarios de Tailwind con color se cuentan solo aquí.
                    anotar("color-literal", n, m.group(0))
        if not css:
            for m in RE_TWPAL.finditer(l):
                anotar("paleta-tailwind", n, m.group(0))
            for m in RE_TWARB.finditer(l):
                if not (RE_HEX.search(m.group(0)) or RE_FUNC.search(m.group(0)) or RE_FSPX.search(m.group(0))):
                    anotar("tw-arbitrario", n, m.group(0))
            for rx in (RE_MOVTW, RE_MOVJS):
                for m in rx.finditer(l):
                    if not tokens:
                        anotar("movimiento-literal", n, m.group(0))
        m = RE_LAYOUT.search(l)
        if m:
            anotar("anima-layout", n, m.group(0))
        m = RE_TALL.search(l)
        if m:
            anotar("transition-all", n, m.group(0))
        if css and not definicion and not tokens:
            m = RE_MOVCSS.search(l) or RE_BEZIER.search(l)
            if m:
                anotar("movimiento-literal", n, l)
        for m in RE_FSPX.finditer(l):
            v = float(next(filter(None, m.groups())))
            if v >= 1:
                anotar("texto-diminuto" if v < 12 else "texto-en-px", n, m.group(0))
        for m in RE_FSREM.finditer(l):
            if 0 < float(next(filter(None, m.groups()))) * 16 < 12:
                anotar("texto-diminuto", n, m.group(0))
        for m in RE_FSVW.finditer(l):
            medio = re.match(r"\s*clamp\(([^,]*),(.*),([^,]*)\)\s*$", m.group(1))
            if not re.search(r"\d(?:rem|em)\b|var\(", medio.group(2) if medio else m.group(1)):
                anotar("texto-solo-vw", n, m.group(0))
        for regla, rx in (("interlineado-fijo", RE_LH), ("tracking-en-px", RE_TRPX), ("texto-justificado", RE_JUST),
                          ("zoom-bloqueado", RE_ZOOM), ("fuente-de-terceros", RE_FTER)):
            m = rx.search(l)
            if m:
                anotar(regla, n, m.group(0))
        m = RE_GRAF.search(l)
        if m and "evilcharts" not in rel.lower():
            anotar("grafico-no-permitido", n, m.group(1))

    if RE_SINFOCO.search(txt) and not RE_FOCO.search(txt):
        m = RE_SINFOCO.search(txt)
        anotar("foco-eliminado", linea(m.start()), m.group(0))
    if css:
        for m in RE_FACE.finditer(txt):
            if "font-display" not in m.group(1) and not re.search(r"src\s*:\s*local\(", m.group(1)):
                anotar("fuente-sin-display", linea(m.start()), "@font-face" + m.group(1)[:60])
    if not css and "app-router-context.shared-runtime" in txt:
        anotar("router-congelado", linea(txt.index("app-router-context.shared-runtime")), "LayoutRouterContext")
    if jsx:
        m = RE_GSAP.search(txt)
        if m and not RE_LIMPIA.search(txt):
            anotar("gsap-sin-limpieza", linea(m.start()), m.group(0))
        for m in RE_PEGAR.finditer(txt):
            anotar("pegar-bloqueado", linea(m.start()), m.group(0))
        for m in RE_CAMPO.finditer(txt):
            at = m.group(1)
            if "placeholder=" in at and not re.search(r"\bid=|aria-label|\{\.\.\.|\blabel=|\btitle=", at) and not re.search(
                    r"<(?:label|Label|Field\w*)\b(?:(?!</(?:label|Label|Field\w*)>).)*$", txt[max(0, m.start() - 400):m.start()], re.S):
                anotar("campo-sin-nombre", linea(m.start()), m.group(0))
        if not en_ds:
            for m in RE_CRUDO.finditer(txt):
                anotar("html-crudo", linea(m.start()), m.group(0) + ">")
        for m in RE_INLINE.finditer(txt):
            cuerpo = m.group(1)
            claves = re.findall(r"[\"']?([\w-]+)[\"']?\s*:", cuerpo)
            fijos = re.search(r":\s*(?:[\"'][^\"']+[\"']|-?\d)", cuerpo)
            if fijos and any(not k.startswith("--") for k in claves):
                anotar("estilo-inline", linea(m.start()), m.group(0))
        for m in RE_CONTROL.finditer(txt):
            attrs = m.group(1)
            if re.search(r"after:|before:|hit-", attrs):
                continue
            tams = [float(t) * 4 for t in RE_TAM.findall(attrs)]
            if tams and min(tams) < 40:
                regla = "area-critica" if min(tams) < 24 else "area-pequena"
                anotar(regla, linea(m.start()), "%g px: %s" % (min(tams), m.group(0)[:70]))
        if re.search(r"(^|/)(page|layout)\.[jt]sx$", rel) and re.match(r"\s*[\"']use client[\"']", txt):
            anotar("use-client-en-ruta", 1, "use client")
    return salida


def exports_de(txt):
    nombres = set(RE_EXPORT.findall(txt))
    for grupo in RE_EXPORTL.findall(txt):
        for parte in grupo.split(","):
            parte = parte.strip()
            if parte.startswith("type "):
                continue
            nombre = re.split(r"\s+as\s+", parte)[-1].strip()
            if re.match(r"^[A-Z]\w*$", nombre):
                nombres.add(nombre)
    return nombres


def todas_deps(raiz):
    try:
        with open(os.path.join(raiz, "package.json"), encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        return {}
    return {**(p.get("dependencies") or {}), **(p.get("devDependencies") or {})}


def dependencias(raiz):
    todas = todas_deps(raiz)
    interes = re.compile(r"^(react|next|tailwindcss|typescript|motion|framer-motion|gsap|lenis|lottie-web|@lottiefiles/.*|highcharts|@highcharts/.*|"
                         r"highcharts-react-official|@astryxdesign/.*|boardui|@base-ui.*|@radix-ui/.*|radix-ui|"
                         r"react-aria.*|@mui/.*|@chakra-ui/.*|@mantine/core|antd|lucide-react|react-icons|"
                         r"@heroicons/.*|@tabler/icons.*|@phosphor-icons/.*|react-hook-form|%s)$" % LIBS_GRAFICOS)
    return {k: v for k, v in sorted(todas.items()) if interes.match(k)}


def informe_md(d):
    s = d["severidad"]
    out = ["# Línea base de UI", "",
           "- **Proyecto:** `%s`" % d["proyecto"],
           "- **Sistema de diseño:** %s" % ("`%s`" % d["ds"] if d["ds"] else "no detectado; indícalo con `--ds`"),
           "- **Archivos revisados:** %d" % d["archivos"],
           "- **Hallazgos:** %d altos, %d medios, %d bajos" % (s["alta"], s["media"], s["baja"]),
           "- **Contempla movimiento reducido:** %s" % ("sí" if d["movimiento_reducido"] else "no"),
           "- **Tamaños de texto en uso:** %s" % (", ".join("%g" % x for x in d["tamanos_de_texto"]) or "ninguno literal"), ""]
    if d["dependencias"]:
        out += ["**Dependencias relevantes:** " + ", ".join("`%s@%s`" % x for x in d["dependencias"].items()), ""]
    if d["componentes"]:
        out += ["**Exports del sistema (%d):** " % len(d["componentes"]) + ", ".join(d["componentes"]), ""]
    out += ["## Por regla", "", "| Severidad | Regla | En el sistema | En la app | Qué significa |",
            "|---|---|---|---|---|"]
    for r, v in d["por_regla"].items():
        out.append("| %s | `%s` | %d | %d | %s |" % (REGLAS[r][0], r, v["ds"], v["app"], REGLAS[r][1]))
    if d["por_modulo"]:
        out += ["", "## Módulos de la app, de menos a más hallazgos", "",
                "| Módulo | Archivos | Hallazgos | Principales |", "|---|---|---|---|"]
        for m in d["por_modulo"]:
            out.append("| `%s` | %d | %d | %s |" % (m["modulo"], m["archivos"], m["total"],
                       ", ".join("%s ×%d" % tuple(x) for x in m["principales"])))
    out += ["", "## Hallazgos", ""]
    por = defaultdict(list)
    for h in d["hallazgos"]:
        por[h["regla"]].append(h)
    for r in d["por_regla"]:
        hs = por[r]
        out += ["### `%s` (%d)" % (r, len(hs)), ""]
        out += ["- `%s:%d` · `%s`" % (h["archivo"], h["linea"], h["muestra"].replace("`", "'")) for h in hs[:15]]
        if len(hs) > 15:
            out.append("- … y %d más en el JSON" % (len(hs) - 15))
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("proyecto")
    ap.add_argument("--ds", help="carpeta del sistema de diseño, relativa al proyecto")
    ap.add_argument("--ruta", help="limita los hallazgos a esta subruta")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    raiz = os.path.abspath(a.proyecto)
    if not os.path.isdir(raiz):
        sys.exit("No existe la carpeta: %s" % raiz)
    ds = os.path.normpath(a.ds) if a.ds else detectar_ds(raiz)
    if a.ds and not os.path.isdir(os.path.join(raiz, ds)):
        sys.exit("No existe la carpeta del sistema: %s" % ds)
    ruta = os.path.normpath(a.ruta) if a.ruta else None
    if ruta and not os.path.exists(os.path.join(raiz, ruta)):
        sys.exit("No existe la ruta: %s" % ruta)

    dentro = lambda rel, base: rel == base or rel.startswith(base + os.sep)
    hallazgos, componentes, modulos = [], set(), defaultdict(set)
    total, reduce_ok, anima = 0, False, None
    tamanos = Counter()
    for ruta_abs in archivos(raiz):
        rel = os.path.relpath(ruta_abs, raiz)
        with open(ruta_abs, encoding="utf-8", errors="replace") as f:
            txt = sin_comentarios(f.read(), os.path.splitext(rel)[1] in ESTILO)
        en_ds = bool(ds) and dentro(rel, ds)
        reduce_ok = reduce_ok or bool(RE_REDUCE.search(txt))
        if en_ds:
            componentes |= exports_de(txt)
        if ruta and not dentro(rel, ruta):
            continue
        total += 1
        tamanos.update(tamanos_de(txt))
        if anima is None:
            m = RE_ANIMA.search(txt)
            if m:
                anima = (rel, txt.count("\n", 0, m.start()) + 1, m.group(0), en_ds)
        nuevos = revisar(rel, txt, en_ds)
        hallazgos += nuevos
        if nuevos and not en_ds:
            modulos[modulo(rel)].add(rel)
    if anima and not reduce_ok:
        hallazgos.append({"regla": "sin-movimiento-reducido", "severidad": "alta", "archivo": anima[0],
                          "linea": anima[1], "muestra": anima[2], "en_ds": anima[3]})
    if len(tamanos) > 10:
        hallazgos.append({"regla": "demasiados-tamanos", "severidad": "media", "archivo": ds or ".", "linea": 1, "en_ds": False,
                          "muestra": "%d tamaños en px: %s" % (len(tamanos), ", ".join("%g" % x for x in sorted(tamanos)))})
    mov = [n for n in ("motion", "framer-motion", "gsap", "animejs", "@react-spring/web", "react-spring") if n in todas_deps(raiz)]
    if len(mov) > 1:
        hallazgos.append({"regla": "varias-librerias-de-movimiento", "severidad": "media", "archivo": "package.json", "linea": 1, "en_ds": False, "muestra": ", ".join(mov)})
    if total == 0:
        sys.exit("No hay archivos de UI que revisar en esa ruta.")

    hallazgos.sort(key=lambda h: (SEV[h["severidad"]], h["regla"], h["archivo"], h["linea"]))
    por_regla = {}
    for h in hallazgos:
        por_regla.setdefault(h["regla"], {"ds": 0, "app": 0})["ds" if h["en_ds"] else "app"] += 1
    por_modulo = []
    for m, fs in modulos.items():
        c = Counter(h["regla"] for h in hallazgos if not h["en_ds"] and modulo(h["archivo"]) == m)
        por_modulo.append({"modulo": m, "archivos": len(fs), "total": sum(c.values()),
                           "principales": c.most_common(3)})
    por_modulo.sort(key=lambda x: (x["total"], x["modulo"]))
    cuenta = Counter(h["severidad"] for h in hallazgos)
    datos = {"proyecto": os.path.basename(raiz), "ds": ds, "archivos": total,
             "severidad": {k: cuenta[k] for k in SEV}, "movimiento_reducido": reduce_ok,
             "tamanos_de_texto": sorted(tamanos), "dependencias": dependencias(raiz), "componentes": sorted(componentes),
             "por_regla": por_regla, "por_modulo": por_modulo, "hallazgos": hallazgos}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    md = informe_md(datos)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(md)
        print("%d archivos · %d altos, %d medios, %d bajos → %s" % (
            total, cuenta["alta"], cuenta["media"], cuenta["baja"], a.md))
    else:
        print(md)


if __name__ == "__main__":
    main()
