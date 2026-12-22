#!/usr/bin/env python3
"""Genera docs/sitio/index.html: la documentación del repo para personas, en un solo archivo sin dependencias.

Uso:  construir_sitio.py [RAIZ] [--salida RUTA] [--comprobar]
  --comprobar   no escribe; termina con 1 si el sitio no refleja las fuentes actuales (para CI)

Lee lo que exista: README.md, memory/*.md, docs/ARCHITECTURE.md, docs/DECISIONS.md, docs/flujos/*.md,
docs/db/*.dbml, docs/diagramas/*.svg, audit/*/ACTIVE_PLAN.md, otros docs/*.md y docs/sitio.json (opcional).
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagramas as dg  # noqa: E402
import esquema as eq  # noqa: E402
from marcado import ancla, convertir, en_linea  # noqa: E402

RECURSOS = Path(__file__).resolve().parent.parent / "assets"
VARS = {"fondo", "superficie", "tinta", "tenue", "linea", "acento", "sobre-acento", "alerta", "fuente", "fuente-titulo", "fuente-codigo", "radio"}
SECRETOS = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{40,}|\bsk-[A-Za-z0-9_-]{24,}|\bxox[abprs]-[\w-]{12,}|\b[a-z][a-z0-9+]*://[^\s:/@<>{}$\[\]]+:(?!(?:password|contraseña|clave|pass|secret|postgres|xxx+|\*+|\.\.\.|…)@)[^\s@/<>{}$\[\]]{3,}@(?!localhost|127\.0\.0\.1|db\b|postgres\b|host\b|servidor\b)")
CAB = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$", re.M)


def secciones(txt, nivel=2):
    """Divide por encabezados de ese nivel, sin mirar dentro de bloques de código: [(título, cuerpo)]; el primero va sin título."""
    res, cod = [["", []]], False
    for l in re.sub(r"<!--.*?-->", "", txt, flags=re.S).split("\n"):
        if re.match(r"\s*(```|~~~)", l):
            cod = not cod
        m = None if cod else re.match(r"^#{%d}\s+(.+?)\s*#*$" % nivel, l)
        if m:
            res.append([m.group(1), []])
        else:
            res[-1][1].append(l)
    return [(t, "\n".join(c).strip()) for t, c in res]


def quitar_titulo(txt, defecto):
    m = re.search(r"^#\s+(.+?)\s*$", txt, re.M)
    return (m.group(1).strip(), txt[:m.start()] + txt[m.end():]) if m else (defecto, txt)


def items(txt):
    """Elementos de primer nivel de una lista, con sus líneas de continuación."""
    res = []
    for l in txt.split("\n"):
        m = re.match(r"^[-*+]\s+(?:\[([ xX~])\]\s+)?(.*)$", l)
        if m:
            res.append([m.group(1), [m.group(2)]])
        elif res and l.strip():
            res[-1][1].append(l.strip())
    return [(e, " ".join(x)) for e, x in res]


def partir_registro(t):
    """`[2026-01-31]` **[Área]** (`ruta`): texto → fecha, área, ruta, texto"""
    f = re.match(r"\s*`?\[?(\d{4}-\d{2}-\d{2})\]?`?\s*", t)
    fecha, t = (f.group(1), t[f.end():]) if f else ("", t)
    a = re.match(r"\*\*\[?([^\]*]+)\]?\*\*\s*", t)
    area, t = (a.group(1).strip(" :"), t[a.end():]) if a else ("", t)
    r = re.match(r"\(\s*(`[^)]*`)\s*\)\s*", t)
    ruta, t = (r.group(1), t[r.end():]) if r else ("", t)
    return fecha, area, ruta.replace("`", ""), t.lstrip(" :–—-")


def es_plantilla(t):
    """Texto de plantilla sin llenar: [Qué se está…]"""
    return bool(re.match(r"^\s*(`?\[YYYY|\[[^\]]{12,}\]\s*$)", t))


class Sitio:
    def __init__(self, raiz):
        self.raiz, self.avisos, self.usados, self.n = raiz, [], {}, 0
        c = raiz / "docs/sitio.json"
        try:
            self.cfg = json.loads(self.leer("docs/sitio.json")) if c.exists() else {}
        except json.JSONDecodeError as e:
            sys.exit("docs/sitio.json no es JSON válido: %s" % e)
        self.vistas, self.rutas = [], {}
        self.excluir = set(self.cfg.get("excluir", []))

    def leer(self, ruta):
        p = self.raiz / ruta
        if not p.is_file() or ruta in getattr(self, "excluir", ()):
            return ""
        t = p.read_text(encoding="utf-8", errors="replace")
        self.usados[ruta] = t
        return t

    def git(self, *a):
        try:
            return subprocess.run(["git", "-C", str(self.raiz), *a], capture_output=True, text=True, timeout=20, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    # --- contenido -------------------------------------------------------------------------------------
    def enlazador(self, origen):
        def f(url):
            if re.match(r"(https?|mailto):", url):
                return url
            if url.startswith("#"):
                return "#" + self.rutas.get(origen, "") + "--" + ancla(url[1:]) if origen in self.rutas else url
            try:
                rel = (self.raiz / origen).parent.joinpath(url.split("#")[0]).resolve().relative_to(self.raiz).as_posix()
            except ValueError:
                return None
            if rel in self.rutas:
                return "#" + self.rutas[rel]
            base = self.cfg.get("repo", "").rstrip("/")
            return "%s/blob/%s/%s" % (base, self.cfg.get("rama", "main"), rel) if base.startswith("https://") else None
        return f

    def diagrama(self, origen):
        def f(lang, cod):
            if lang != "mermaid":
                return None
            self.n += 1
            id, linea = "dg%d" % self.n, cod.strip().split("\n")[0].strip()
            m = re.search(r"accTitle:\s*(.+)", cod)
            titulo = m.group(1).strip() if m else "Diagrama %d" % self.n
            try:
                if linea.startswith("sequenceDiagram"):
                    svg, pasos = dg.dibujar_secuencia(cod, titulo, id)
                    lis = "".join('<li style="--n:%d">%s</li>' % (n, escape(t)) for n, t in pasos)
                    return svg + '<details><summary>Leer los pasos como lista</summary><ol class="pasos">%s</ol></details>' % lis
                return dg.dibujar_flujo(cod, titulo, id)
            except dg.NoAdmitido as e:
                self.avisos.append("%s: un diagrama Mermaid no se dibujó (%s). Usa flowchart o sequenceDiagram, o expórtalo a docs/diagramas/*.svg" % (origen, e))
                return None
        return f

    def md(self, txt, origen, nivel=0):
        return convertir(txt, self.enlazador(origen), self.diagrama(origen), nivel, self.rutas.get(origen, "x") + "--")

    def linea(self, t, origen):
        return en_linea(t, self.enlazador(origen))

    def vista(self, id, titulo, html, menu=None, sub=(), cuenta=None):
        if html:
            self.vistas.append(dict(id=id, titulo=titulo, html=html, menu=menu or titulo, sub=sub, cuenta=cuenta))

    def registro(self, t, origen, extra="", item=True):
        fecha, area, ruta, texto = partir_registro(t)
        datos = "".join("<span>%s</span>" % x for x in (escape(area), "<code>%s</code>" % escape(ruta) if ruta else "", escape(fecha)) if x)
        return '<li%s%s><div>%s</div>%s</li>' % (extra, ' data-item="%s"' % escape(area) if item else "", self.linea(texto, origen), '<div class="dato">%s</div>' % datos if datos else "")

    def filtro(self, zona, textos, que):
        areas = sorted({partir_registro(t)[1] for t in textos} - {""})
        if len(textos) < 8:
            return ""
        sel = '<label>Área<select><option value="">Todas</option>%s</select></label>' % "".join('<option>%s</option>' % escape(a) for a in areas) if len(areas) > 1 else ""
        return '<div class="controles sin-js-no" data-filtra="%s"><label>Buscar en %s<input type="search"></label>%s<span role="status" class="dato"></span></div>' % (zona, que, sel)

    def inicio(self, nombre):
        estado, lema = self.leer("memory/STATE.md"), self.cfg.get("descripcion", "")
        if not lema:
            lect = re.sub(r"<!--.*?-->|```.*?```", "", self.leer("README.md"), flags=re.S)
            lect = re.sub(r"^\s*(?:#|[-*|>]\s?|\d+\.\s).*$|\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)|!\[[^\]]*\]\([^)]*\)|<[^>]+>", "", lect, flags=re.M)
            for p in re.split(r"\n\s*\n", lect):
                if len(p.strip()) > 30:
                    lema = " ".join(p.split())
                    break
        h = ["<h1>%s</h1>" % escape(nombre), '<p class="entrada">%s</p>' % self.linea(lema, "README.md") if lema else ""]
        sec = {t.lower().split(" (")[0]: c for t, c in secciones(estado)}
        busca = lambda *k: next((c for t, c in sec.items() if any(x in t for x in k) and any(not es_plantilla(i) for _, i in items(c) or [("", c)])), "")
        foco, prox, hecho = busca("foco", "focus"), busca("próximo", "proximo", "next"), busca("completado", "completed")
        izq = []
        if foco:
            izq.append('<h2>En qué se trabaja ahora</h2><div class="prosa">%s</div>' % self.md(foco, "memory/STATE.md", 1))
        if prox:
            izq.append('<div class="siguiente"><h2>Lo que sigue</h2>%s</div>' % self.md(prox, "memory/STATE.md", 1))
        altas = [t for e, t, p in self.pendientes if p == "alta"]
        der = ""
        if altas:
            der = '<div><h2>Prioridad alta</h2><ul class="lista">%s</ul>%s</div>' % (
                "".join(self.registro(t, "memory/BACKLOG.md", item=False) for t in altas[:4]),
                '<p class="dato"><a href="#pendiente">%s</a></p>' % ("Ver los %d de prioridad alta" % len(altas) if len(altas) > 4 else "Ver todo lo pendiente"))
        if izq or der:
            h.append('<div class="ahora">%s%s</div>' % ("<div>%s</div>" % "".join(izq) if izq else "", der))
        hs = [t for _, t in items(hecho) if not es_plantilla(t)]
        if hs:
            h.append('<div class="bloque"><h2>Terminado hace poco</h2><ul class="lista">%s</ul></div>' % "".join(self.registro(t, "memory/STATE.md", item=False) for t in hs[:10]))
        f = re.search(r"\d{4}-\d{2}-\d{2}", estado)
        if f:
            h.append('<p class="dato bloque">Estado escrito el <span data-fecha="%s">%s</span>.</p>' % (f.group(), f.group()))
        if not estado:
            self.avisos.append("Falta memory/STATE.md: la portada queda sin foco ni próximo paso")
        self.vista("inicio", nombre, "".join(h), "Hoy")

    def flujos(self):
        arq = self.leer("docs/ARCHITECTURE.md")
        if arq:
            self.vista("arquitectura", "Cómo está armado", '<h1>Cómo está armado</h1><div class="prosa">%s</div>' % self.md(quitar_titulo(arq, "")[1], "docs/ARCHITECTURE.md"))
        docs = self.docs_flujos
        if docs:
            subs, h = [], ["<h1>Flujos</h1>", '<p class="entrada">Qué pasa, paso a paso, cuando se usa el sistema.</p>']
            for r, id, t in docs:
                h.append('<section class="grupo" id="%s"><h2>%s</h2><div class="prosa">%s</div></section>' % (id, self.linea(t, r), self.md(quitar_titulo(self.leer(r), "")[1], r, 1)))
                subs.append((id, t))
            h.insert(2, self.selector(subs, "Flujos"))
            self.vista("flujos", "Flujos", "".join(h), sub=subs)

    @staticmethod
    def selector(subs, que):
        return '<nav class="grupos" aria-label="%s">%s</nav>' % (que, "".join('<a href="#%s">%s</a>' % (i, escape(t)) for i, t in subs)) if len(subs) > 1 else ""

    def datos(self):
        rutas = [p.relative_to(self.raiz).as_posix() for p in sorted((self.raiz / "docs/db").glob("*.dbml"))]
        rutas = [r for r in rutas if r not in self.excluir]
        if not rutas:
            return
        [self.leer(r) for r in rutas]
        try:
            e = eq.leer_dbml([self.raiz / r for r in rutas])
        except Exception as x:  # noqa: BLE001 - un DBML inválido no debe tirar el resto del sitio
            self.avisos.append("No pude leer el DBML (%s): valida con `npx -y @dbml/cli dbml2sql`" % type(x).__name__)
            return
        if not e.tablas:
            return
        self.avisos += e.avisos
        grupos = e.grupos
        if not grupos:
            peso = eq.relevancia(e)
            grupos = sorted(eq.proponer_grupos(e), key=lambda g: -sum(peso[t] for t in g.tablas))[:6]
            self.avisos.append("El DBML no define TableGroup: mostré las %d zonas más conectadas, agrupadas por máquina. Define los grupos con ayuda de esquema.py" % len(grupos))
        grupos = [g for g in grupos if g.tablas]
        de = {}
        for g in grupos:
            for t in g.tablas:
                de.setdefault(t, g)
        ids, subs, h = {}, [], []
        for g in grupos:
            id = "datos-" + ancla(g.nombre)
            while id in ids.values():
                id += "-2"
            ids[g.nombre] = id
            subs.append((id, g.nombre))
        for g in grupos:
            id = ids[g.nombre]
            ver = g.tablas
            if len(ver) > eq.MAX_TABLAS:
                peso = eq.relevancia(e)
                ver = sorted(ver, key=lambda t: -peso[t])[:eq.MAX_TABLAS]
                self.avisos.append("El grupo «%s» tiene %d tablas: dibujé las %d más conectadas. Divídelo" % (g.nombre, len(g.tablas), len(ver)))
            self.n += 1
            con_rel = any(r.hija in ver for r in e.refs)
            svg = dg.dibujar_tablas(e, ver, "Tablas de %s y sus relaciones" % g.nombre, "dg%d" % self.n) if con_rel or len(ver) <= 3 else ""
            vecinos = {}
            for r in e.refs:
                a, b = de.get(r.padre), de.get(r.hija)
                if a and b and a is not b and g in (a, b):
                    vecinos.setdefault((b if a is g else a).nombre, set()).add(r.padre)
            con = "".join('<li><a href="#%s">%s</a>, por %s</li>' % (ids[n], escape(n), " y ".join(self.boton(e, t) for t in sorted(ts))) for n, ts in vecinos.items())
            cascada = any(r.al_borrar.lower() == "cascade" and r.hija in ver for r in e.refs)
            ley = "<span>La línea se abre en tres del lado que tiene muchos.</span>" + ('<span class="roja">En rojo: al borrar el registro principal se borran también sus dependientes.</span>' if cascada else "") if svg and con_rel else ""
            filas = "".join("<tr><td>%s</td><td>%s</td></tr>" % (self.boton(e, t), self.linea(e.tablas[t].nota, rutas[0]) or '<span class="dato">Sin descripción</span>') for t in g.tablas)
            h.append('<section class="grupo" id="%s"><h2>%s</h2>%s%s%s<div class="bloque"><h3>Qué guarda cada tabla</h3><div class="tabla-md"><table><thead><tr><th scope="col">Tabla</th><th scope="col">Para qué</th></tr></thead><tbody>%s</tbody></table></div></div>%s</section>' % (
                id, escape(g.nombre), '<div class="prosa">%s</div>' % self.md(g.nota, rutas[0], 2) if g.nota else "", svg, '<p class="leyenda">%s</p>' % ley if ley else "", filas,
                '<div class="bloque"><h3>Se conecta con</h3><ul class="lista">%s</ul></div>' % con if con else ""))
        todas = sorted(e.tablas.values(), key=lambda t: t.corto)
        fuera = [t for t in todas if t.nombre not in de]
        lista = ""
        if fuera or len(todas) > 12:
            lista = '<div class="bloque"><h2 id="datos--todas">Buscar entre las %d tablas</h2><div class="controles sin-js-no" data-filtra="todas"><label>Nombre, columna o descripción<input type="search"></label><span role="status" class="dato"></span></div><ul class="columnas" id="todas">%s</ul></div>' % (len(todas), "".join(
                '<li data-item="">%s<span class="oculto">%s %s</span></li>' % (self.boton(e, t.nombre), escape(t.nota), escape(" ".join(c.nombre for c in t.columnas))) for t in todas))
        intro = '<p class="entrada">%d tablas, vistas por partes. Elige una tabla para ver sus columnas y con qué se relaciona.</p>' % len(todas) if len(grupos) > 1 else '<p class="entrada">Elige una tabla para ver sus columnas y con qué se relaciona.</p>'
        fichas = '<div class="fichas" aria-label="Detalle de cada tabla">%s</div>' % "".join(self.ficha(e, t, ids[de[t.nombre].nombre] if t.nombre in de else "") for t in todas)
        self.vista("datos", "Datos", "<h1>Datos</h1>" + intro + self.selector(subs, "Partes de la base de datos") + "".join(h) + lista + fichas, sub=subs)

    @staticmethod
    def boton(e, t):
        return '<button type="button" class="ver" data-tabla="%s">%s</button>' % (escape(t), escape(e.tablas[t].corto))

    def ficha(self, e, t, grupo):
        filas = []
        for c in t.columnas:
            reg = [x for x in ("Identifica la fila" if c.pk else "", "Único" if c.unica else "", "Opcional" if not c.obligatoria else "", "Por defecto <code>%s</code>" % escape(c.defecto) if c.defecto else "") if x]
            det = self.linea(c.nota, "") + (" " if c.nota and c.fk else "") + ("Apunta a " + self.boton(e, c.fk) if c.fk else "")
            val = e.enums.get(c.tipo if "." in c.tipo else "public." + c.tipo)
            det += (" " if det else "") + "Valores: " + ", ".join("<code>%s</code>" % escape(v) for v in val) if val else ""
            filas.append("<tr><td><code>%s</code></td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>" % (escape(c.nombre), escape(c.tipo), ". ".join(reg), det))
        usan = sorted({r.hija for r in e.refs if r.padre == t.nombre and r.hija != t.nombre})
        ind = "".join("<li><code>%s</code>%s</li>" % (escape(", ".join(c)), ", único" if u else "") for c, u in t.indices)
        return ('<article class="ficha" data-ficha="%s"><header><h3>%s</h3></header>%s<div class="tabla-md" tabindex="0"><table><thead><tr><th scope="col">Columna</th><th scope="col">Tipo</th><th scope="col">Reglas</th><th scope="col">Detalle</th></tr></thead><tbody>%s</tbody></table></div>%s%s</article>') % (
            escape(t.nombre), escape(t.corto), '<p class="texto">%s</p>' % self.linea(t.nota, "") if t.nota else "", "".join(filas),
            "<p>La usan: %s</p>" % ", ".join(self.boton(e, u) for u in usan) if usan else "", '<div class="prosa"><h4>Índices</h4><ul>%s</ul></div>' % ind if ind else "")

    def leer_pendientes(self):
        self.pendientes = []
        for t, c in secciones(self.leer("memory/BACKLOG.md")):
            p = "alta" if re.search(r"\balta|high", t, re.I) else "otra"
            self.pendientes += [(e, x, p) for e, x in items(c) if e not in ("x", "X") and not es_plantilla(x) and "YYYY" not in x]

    def pendiente(self):
        h = []
        if self.pendientes:
            textos = [t for _, t, _ in self.pendientes]
            h.append(self.filtro("lista-pend", textos, "lo pendiente") + '<div id="lista-pend">')
            for clave, tit in (("alta", "Prioridad alta"), ("otra", "Puede esperar")):
                g = [t for _, t, p in self.pendientes if p == clave]
                if g:
                    h.append('<div class="bloque"><h2>%s</h2><ul class="lista">%s</ul></div>' % (tit, "".join(self.registro(t, "memory/BACKLOG.md", ' class="alta"' if clave == "alta" else "") for t in g)))
            h.append("</div>")
        for p in sorted(self.raiz.glob("audit/*/ACTIVE_PLAN.md")):
            r = p.relative_to(self.raiz).as_posix()
            txt = self.leer(r)
            est = re.findall(r"^\s*(?:[-*+]|\|)?\s*.*?\[([ xX~])\]", txt, re.M)
            if not txt or not est:
                continue
            hecho, sv = sum(x in "xX" for x in est), est.count("~")
            tit = quitar_titulo(txt, p.parent.name)[0]
            abiertos = [l for l in txt.split("\n") if re.search(r"\[[ ~]\]", l)]
            lis = "".join("<li>%s</li>" % self.linea(re.sub(r"^\s*[-*+|]?\s*", "", re.sub(r"\s*\[([ ~])\]\s*", lambda m: " (sin verificar) " if m.group(1) == "~" else " ", l)).strip(" |").replace("|", ", "), r) for l in abiertos[:12])
            h.append('<div class="bloque"><h2>%s</h2><p>%d de %d hechos%s</p><progress max="%d" value="%d">%d de %d</progress>%s</div>' % (
                escape(tit), hecho, len(est), ", %d sin verificar" % sv if sv else "", len(est), hecho, hecho, len(est), '<details><summary>Ver lo que falta</summary><ul class="lista">%s</ul></details>' % lis if lis else ""))
        if h:
            self.vista("pendiente", "Pendiente", "<h1>Pendiente</h1>" + "".join(h), cuenta=len(self.pendientes) or None)

    def saber(self):
        dec, h = self.leer("docs/DECISIONS.md"), []
        ds = [(t, c) for t, c in secciones(dec) if t and "YYYY" not in t]
        if ds:
            h = ["<h1>Decisiones</h1>", '<p class="entrada">Qué se eligió y por qué, para no deshacerlo sin querer.</p>']
            for t, c in sorted(ds, key=lambda x: (re.search(r"\d{4}-\d\d-\d\d", x[0]) or [""])[0], reverse=True):
                f, _, _, tt = partir_registro(t)
                h.append('<div class="bloque"><h2>%s</h2>%s<div class="prosa">%s</div></div>' % (self.linea(tt or t, "docs/DECISIONS.md"), '<p class="dato">%s</p>' % f if f else "", self.md(c, "docs/DECISIONS.md", 1)))
            self.vista("decisiones", "Decisiones", "".join(h))
        its = [t for _, t in items(self.leer("memory/DISCOVERIES.md")) if "YYYY" not in t and not es_plantilla(t)]
        if its:
            its.sort(key=lambda t: partir_registro(t)[0], reverse=True)
            self.vista("hallazgos", "Hallazgos", '<h1>Hallazgos</h1><p class="entrada">Rarezas del sistema que ya hicieron tropezar a alguien.</p>%s<ul class="lista bloque" id="lista-hall">%s</ul>' % (
                self.filtro("lista-hall", its, "los hallazgos"), "".join(self.registro(t, "memory/DISCOVERIES.md") for t in its)))

    def guias(self):
        if self.docs_guias:
            subs = [(id, t) for _, id, t in self.docs_guias]
            h = "".join('<section class="grupo" id="%s"><h2>%s</h2><div class="prosa">%s</div></section>' % (id, self.linea(t, r), self.md(quitar_titulo(self.leer(r), "")[1], r, 1)) for r, id, t in self.docs_guias)
            self.vista("guias", "Guías", "<h1>Guías</h1>" + self.selector(subs, "Guías") + h, sub=subs)

    def dibujos(self):
        ps = sorted((self.raiz / "docs/diagramas").glob("*.svg"))
        h = []
        for p in ps:
            r = p.relative_to(self.raiz).as_posix()
            txt = self.leer(r)
            if not txt:
                continue
            t = re.search(r"<title[^>]*>([^<]+)", txt)
            t = t.group(1).strip() if t else p.stem.replace("-", " ").capitalize()
            h.append('<div class="bloque"><h2>%s</h2><figure><img alt="%s" src="data:image/svg+xml;base64,%s"></figure></div>' % (t, escape(t), base64.b64encode(txt.encode()).decode()))
        if h:
            self.vista("diagramas", "Diagramas", "<h1>Diagramas</h1>" + "".join(h))

    # --- apariencia ------------------------------------------------------------------------------------
    def tokens(self):
        """Conecta las variables del sitio a los tokens del proyecto. Solo copia declaraciones de variables."""
        ds = self.cfg.get("sistema_de_diseno") or {}
        if not ds:
            return ""
        css, partes = "", []
        for r in ds.get("css", []):
            t = self.leer(r)
            if not t:
                sys.exit("docs/sitio.json: no existe %s" % r)
            css += "\n" + re.sub(r"/\*.*?\*/", "", t, flags=re.S)
        definidas = set()

        def bloques(t, media=""):
            i = 0
            while True:
                m = re.compile(r"([^{};]+)\{").search(t, i)
                if not m:
                    return
                n, j = 1, m.end()
                while j < len(t) and n:
                    n += (t[j] == "{") - (t[j] == "}")
                    j += 1
                sel, cuerpo, i = m.group(1).strip(), t[m.end():j - 1], j
                if re.match(r"@layer|@supports", sel):
                    bloques(cuerpo, media)
                elif sel.startswith("@media"):
                    if "prefers-color-scheme" in sel:
                        bloques(cuerpo, "dark" if "dark" in sel else "light")
                elif re.match(r"@theme\b", sel) or re.search(r":root|^html|\.dark\b|\.light\b|\[data-(theme|mode|tema|color-scheme)", sel):
                    ds_ = re.findall(r"(--[\w-]+)\s*:\s*((?:[^;{}\"']|\"[^\"]*\"|'[^']*')+?)\s*(?:;|$)", cuerpo)
                    ds_ = [(k, v) for k, v in ds_ if v != "initial" and not k.endswith("-*") and "url(" not in v and v != "var(%s)" % k]
                    if ds_:
                        definidas.update(k for k, _ in ds_)
                        s = ":root" if sel.startswith("@theme") else sel
                        if media:
                            s = ':root[data-tema="%s"]' % ("oscuro" if media == "dark" else "claro")
                        partes.append("%s{%s}" % (s, "".join("%s:%s;" % x for x in ds_)))
        bloques(css)
        malas = set(ds.get("variables", {})) | set(ds.get("variables_oscuro", {}))
        malas -= VARS
        if malas:
            sys.exit("docs/sitio.json: variables que el sitio no usa: %s. Existen: %s" % (", ".join(sorted(malas)), ", ".join(sorted(VARS))))
        for sel, v in ((":root,:root[data-tema]", ds.get("variables", {})), (':root[data-tema="oscuro"]', ds.get("variables_oscuro", {}))):
            for x in v.values():
                if re.search(r"[{};<]|url\(", x):
                    sys.exit("docs/sitio.json: valor no admitido: %s" % x)
                for u in re.findall(r"var\((--[\w-]+)\s*\)", x):
                    if u not in definidas and u[2:] not in VARS:
                        self.avisos.append("El token %s no está en los CSS indicados: el sitio no lo podrá usar" % u)
            if v:
                partes.append("%s{%s}" % (sel, "".join("--%s:%s;" % x for x in v.items())))
        faltan = {"fondo", "tinta", "acento", "fuente"} - set(ds.get("variables", {}))
        if faltan:
            self.avisos.append("El sistema de diseño no cubre: %s. Esas partes quedan con la apariencia neutra" % ", ".join(sorted(faltan)))
        for f in ds.get("fuentes", []):
            p = self.raiz / f["archivo"]
            if not p.is_file():
                sys.exit("docs/sitio.json: no existe la fuente %s" % f["archivo"])
            b = p.read_bytes()
            self.usados[f["archivo"]] = hashlib.sha256(b).hexdigest()
            partes.insert(0, '@font-face{font-family:"%s";font-weight:%s;font-style:%s;font-display:swap;src:url(data:font/%s;base64,%s)}' % (
                f["familia"], f.get("peso", "400"), f.get("estilo", "normal"), p.suffix.lstrip("."), base64.b64encode(b).decode()))
        return "\n".join(partes)

    # --- armado ----------------------------------------------------------------------------------------
    def construir(self):
        nombre = self.cfg.get("titulo") or re.sub(r"[`*]|<[^>]+>|!?\[([^\]]*)\]\([^)]*\)", r"\1", quitar_titulo(self.leer("README.md"), self.raiz.name)[0]).strip() or self.raiz.name
        fijos = {"docs/ARCHITECTURE.md", "docs/DECISIONS.md"}

        def reunir(ps, pre):
            res = []
            for p in ps:
                r = p.relative_to(self.raiz).as_posix()
                if r in fijos or r in self.excluir or not self.leer(r).strip():
                    continue
                id = pre + ancla(p.stem.lower())
                res.append((r, id, re.sub(r"[`*]", "", quitar_titulo(self.leer(r), p.stem)[0])))
                self.rutas[r] = id
            return res
        self.docs_flujos = reunir(sorted((self.raiz / "docs/flujos").glob("*.md")), "flujo-")
        guias = [self.raiz / g for g in self.cfg["guias"]] if "guias" in self.cfg else [p for p in [self.raiz / "README.md", self.raiz / "CONTRIBUTING.md", *sorted((self.raiz / "docs").glob("*.md"))] if p.is_file()]
        self.docs_guias = [(r, i, "Instalar y usar" if r == "README.md" else t) for r, i, t in reunir(guias, "guia-")]
        for r, i in (("docs/ARCHITECTURE.md", "arquitectura"), ("docs/DECISIONS.md", "decisiones"), ("memory/BACKLOG.md", "pendiente"), ("memory/STATE.md", "inicio"), ("memory/DISCOVERIES.md", "hallazgos")):
            if (self.raiz / r).is_file():
                self.rutas[r] = i
        self.leer_pendientes()
        self.inicio(nombre)
        self.flujos()
        self.datos()
        self.dibujos()
        self.pendiente()
        self.saber()
        self.guias()
        tokens = self.tokens()
        for r, t in self.usados.items():
            m = SECRETOS.search(t)
            if m:
                sys.exit("DETENIDO: %s, línea %d, parece contener una credencial. Quítala, cámbiala en el servicio y vuelve a generar." % (r, t[:m.start()].count("\n") + 1))
        nav = "".join('<li><a href="#%s"><span>%s</span>%s</a>%s</li>' % (v["id"], escape(v["menu"]), '<span>%d<span class="oculto"> pendientes</span></span>' % v["cuenta"] if v["cuenta"] else "", "") for v in self.vistas)
        cuerpo = "\n".join('<section class="vista" id="%s" tabindex="-1">%s</section>' % (v["id"], v["html"]) for v in self.vistas)
        css = (RECURSOS / "sitio.css").read_text(encoding="utf-8").replace("/*TOKENS*/", tokens)
        js = (RECURSOS / "sitio.js").read_text(encoding="utf-8")
        h = hashlib.sha256()
        for r in sorted(self.usados):
            h.update((r + "\0" + self.usados[r] + "\0").encode())
        h.update((css + js + "".join((Path(__file__).parent / f).read_text(encoding="utf-8") for f in ("construir_sitio.py", "diagramas.py", "esquema.py", "marcado.py"))).encode())
        huella = h.hexdigest()[:16]
        ultima = self.git("log", "-1", "--format=%h %cs", "--", *sorted(self.usados)).split()
        origen = "Generado desde los documentos del repositorio" + (", último cambio %s (<code>%s</code>)." % (ultima[1], ultima[0]) if len(ultima) == 2 else ".")
        oscuro = (self.cfg.get("sistema_de_diseno") or {}).get("modo_oscuro", True)
        tema = ("(function(){var r=document.documentElement;r.classList.add('con-js');window.ponerTema=function(t){r.dataset.tema=t;var o=t==='oscuro';r.classList.toggle('dark',o);r.classList.toggle('light',!o);"
                "r.dataset.theme=o?'dark':'light'};var t;try{t=localStorage.getItem('forja-docs-tema')}catch(e){}ponerTema(%s)})()" % ("t||(matchMedia('(prefers-color-scheme: dark)').matches?'oscuro':'claro')" if oscuro else "'claro'"))
        html = """<!DOCTYPE html>
<html lang="%s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="generator" content="forja-docs">
<meta name="forja-docs-huella" content="%s">
<title>%s</title>
<script>%s</script>
<style>%s</style>
</head>
<body>
<a class="saltar" href="#contenido">Ir al contenido</a>
<div class="marco-sitio">
<div class="lateral"><a class="proyecto" href="#inicio">%s</a><nav aria-label="Secciones"><ul>%s</ul></nav>
<div class="pie">%s<span>%s</span></div></div>
<main id="contenido">%s</main>
</div>
<dialog id="dialogo"></dialog>
<script>%s</script>
</body>
</html>
""" % (escape(self.cfg.get("idioma", "es")), huella, escape(nombre), tema, css, escape(nombre), nav,
            '<button class="boton" type="button" id="tema">Cambiar a claro u oscuro</button>' if oscuro else '<button type="button" id="tema" hidden></button>', origen, cuerpo, js)
        return html, huella


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("raiz", nargs="?", default=".")
    a.add_argument("--salida", default="docs/sitio/index.html")
    a.add_argument("--comprobar", action="store_true")
    o = a.parse_args()
    raiz = Path(o.raiz).resolve()
    if not raiz.is_dir():
        sys.exit("No existe la carpeta %s" % raiz)
    s = Sitio(raiz)
    html, huella = s.construir()
    sal = raiz / o.salida
    if o.comprobar:
        ok = sal.is_file() and 'content="%s"' % huella in sal.read_text(encoding="utf-8")
        print("El sitio está al día." if ok else "El sitio NO refleja las fuentes: vuelve a generarlo.")
        sys.exit(0 if ok else 1)
    sal.parent.mkdir(parents=True, exist_ok=True)
    sal.write_text(html, encoding="utf-8")
    print("%s (%d KB): %s" % (sal, len(html.encode()) // 1024, ", ".join(v["menu"] for v in s.vistas)))
    for x in dict.fromkeys(s.avisos):
        print("Aviso: " + x)


if __name__ == "__main__":
    main()
