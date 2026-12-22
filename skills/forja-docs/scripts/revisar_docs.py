#!/usr/bin/env python3
"""Contrasta los documentos con el repo. Solo lee.

Uso: revisar_docs.py [RAIZ] [--ci] [--todo]
  --ci     termina con 1 si hay hallazgos altos
  --todo   revisa cada .md del repo; sin esto, la raíz, docs/, memory/, audit/ y los README y CLAUDE de cada carpeta

Comprueba enlaces, rutas y comandos citados, variables sin documentar, tamaño y carga de CLAUDE.md/AGENTS.md,
formato de memory/, plantillas sin llenar, credenciales y documentos que quedaron atrás.
No juzga si lo escrito es cierto: eso se comprueba leyendo el código.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from construir_sitio import SECRETOS, items, partir_registro, secciones  # noqa: E402
from inventario import archivos, comandos, git, texto, variables  # noqa: E402
from marcado import ancla  # noqa: E402

PM = {"install", "i", "ci", "add", "init", "exec", "dlx", "x", "create", "audit", "outdated", "update", "remove", "publish", "login", "why", "ls", "list", "link", "pack", "version", "view", "import", "store", "config", "cache"}


def git_ignora(raiz, rutas):
    """Rutas generadas (cachés, builds): que no estén es normal."""
    if not rutas:
        return []
    r = subprocess.run(["git", "-C", str(raiz), "check-ignore", *sorted({x for p in rutas for x in (p, p + "/")})], capture_output=True, text=True)
    return r.stdout.split("\n")


def main():
    ci = "--ci" in sys.argv
    args = [a for a in sys.argv[1:] if a not in ("--ci", "--todo")]
    if args and args[0] in ("-h", "--help"):
        sys.exit(__doc__)
    raiz = Path(args[0] if args else ".").resolve()
    if not raiz.is_dir():
        sys.exit("No existe la carpeta %s" % raiz)
    fs = archivos(raiz)
    todos = set(fs) | {"/".join(f.split("/")[:i]) for f in fs for i in range(1, f.count("/") + 1)}
    h = []
    alto, medio, bajo = (lambda f, t, l=0, n=n: h.append((n, f + (":%d" % l if l else ""), t)) for n in (0, 1, 2))
    vivos = [f for f in fs if f.endswith(".md") and not re.search(r"^(docs/sitio/|\.changeset/|\.github/)|(^|/)(CHANGELOG|LICENSE|CODE_OF_CONDUCT)[^/]*$|^audit/.*\d{4}-\d{2}-\d{2}|(^|/)(archivo|archive)/|(^|/)(skills|commands|templates?|fixtures|examples?)/", f, re.I)
             and ("--todo" in sys.argv or re.match(r"(docs|memory|audit)/|[^/]+$", f) or f.split("/")[-1] in ("README.md", "CLAUDE.md", "AGENTS.md"))]
    T = {f: texto(raiz / f) for f in vivos}

    # Existencia
    readme = next((f for f in fs if re.fullmatch(r"readme(\.\w+)?", f, re.I)), None)
    if not readme:
        alto("README.md", "No existe")
    agentes = [f for f in ("CLAUDE.md", ".claude/CLAUDE.md", "AGENTS.md") if f in fs]
    if not agentes:
        medio("CLAUDE.md", "No hay CLAUDE.md ni AGENTS.md: un agente parte sin mapa")
    if not any(re.match(r"(licen[sc]e|copying)", f, re.I) for f in fs) and not any(re.search(r"^#+\s.*licen", t, re.I | re.M) for f, t in T.items() if f == readme):
        bajo("README.md", "No dice la licencia ni si el repo es privado")

    # CLAUDE.md y AGENTS.md
    cl = next((f for f in agentes if f.endswith("CLAUDE.md")), None)
    if cl and "AGENTS.md" in agentes and not re.search(r"^\s*@(\./|\.\./)?AGENTS\.md", T[cl], re.M) and not (raiz / cl).is_symlink():
        alto(cl, "Convive con AGENTS.md sin importarlo: por defecto Claude Code lee solo CLAUDE.md. Agrega una línea `@AGENTS.md`")
    for f in vivos:
        if f.split("/")[-1] in ("CLAUDE.md", "AGENTS.md"):
            n = T[f].count("\n") + 1
            if n > 150:
                (alto if n > 300 else medio)(f, "%d líneas: se carga en cada sesión. Baja de 150 moviendo detalle a docs/" % n)

    # Comandos
    cmds = comandos(raiz, fs)
    npm = {k for f, c in cmds.items() if f.endswith("package.json") for k in c}
    make = {k for f, c in cmds.items() if not f.endswith(("package.json", ".toml")) for k in c}
    incluye = any(re.search(r"^-?include\b|^import\b", texto(raiz / f), re.M) for f in cmds if not f.endswith((".json", ".toml")))
    hay_js = any(f.endswith("package.json") for f in fs)

    citadas = []
    ramas = {f.split("/")[0] for f in fs if "/" in f}
    for f, t in T.items():
        cod, historia = False, bool(f.startswith("memory/") or re.match(r"docs/(DECISIONS\.md|adrs?/|decisions/)|audit/", f))
        anclas = set()
        for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*$|(?:id|name)=\"([^\"]+)\"", t, re.M):
            anclas.add(ancla(re.sub(r"[`*]|\]\([^)]*\)", "", m.group(1))) if m.group(1) else m.group(2))
        for i, l in enumerate(t.split("\n"), 1):
            if re.match(r"\s*(```|~~~)", l):
                cod = not cod
                continue
            orden = l if cod else " ; ".join(re.findall(r"`([^`]+)`", l))
            if hay_js and not historia:
                for m in re.finditer(r"\b(npm|pnpm|yarn|bun)\s+(?:(?:--prefix|-C|--filter|--cwd|-w|--workspace)[ =]\S+\s+)*(run\s+)?([a-z][\w:-]*)(?![\w./:@])", orden):
                    g, corre, s = m.group(1), m.group(2), m.group(3)
                    if s in npm or s == "run" or not corre and (s in PM or g == "npm" and s not in ("start", "test") or g in ("bun", "yarn", "pnpm") and s not in ("dev", "build", "start", "lint", *(() if g == "bun" else ("test",)))) or corre and g == "bun" and s in ("tsc", "prettier", "eslint", "vitest", "biome"):
                        continue
                    alto(f, "`%s` no existe en los scripts de package.json" % m.group(0).strip(), i)
            if make and not incluye and not historia:
                for m in re.finditer(r"(?:^|[;&]\s*|\$ )(?:make|just)\s+([a-z][\w-]*)\b", orden.strip()):
                    if m.group(1) not in make:
                        alto(f, "`%s` no existe en el Makefile" % m.group(0).strip(" ;&$"), i)
            m = SECRETOS.search(l)
            if m:
                alto(f, "Parece una credencial. Quítala, cámbiala en el servicio y revisa el historial de git", i)
            if cod:
                continue
            for m in re.finditer(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)", re.sub(r"`[^`]*`", "", l)):
                u = m.group(1).strip("<>")
                if re.match(r"\w+:|//", u) or u.startswith("{"):
                    continue
                ruta, _, frag = u.partition("#")
                if not ruta:
                    if not {frag, ancla(frag).strip("-"), re.sub(r"-\d+$", "", frag)} & anclas:
                        medio(f, "El enlace #%s no apunta a ningún título" % frag, i)
                    continue
                p = (raiz / ruta.lstrip("/")) if ruta.startswith("/") else (raiz / f).parent / ruta
                if not p.exists():
                    alto(f, "Enlace roto: %s" % ruta, i)
            for m in re.findall(r"`([\w@.()\[\]-]+(?:/[\w@.()\[\]*-]+)+/?)(?::\d+)?`", l):
                r = m.rstrip("/")
                if r.split("/")[0] in ramas and "*" not in r and "YYYY" not in r and r not in todos and not any((q / r).exists() for q in [raiz, *(raiz / f).parents][:9]):
                    citadas.append((f, m, i, historia, r))
            if re.search(r"YYYY-MM-DD\]|^\s*-\s*\[(Qué|Acción|Breve|Describe)[^\]]*\]\s*$|\b(lorem ipsum|TBD|por completar)\b", l, re.I) or re.search(r"\[(Nombre( del proyecto)?|comando|carpeta/|crear|aplicar|Una frase|Qué hace y|Regla\.|Pieza|Dos o tres frases|Herramienta y|Falla|Algo que siempre)[^\]]*\](?!\()", l):
                medio(f, "Quedó texto de plantilla", i)

    ignoradas = set(git_ignora(raiz, [c[4] for c in citadas]))
    for f, m, i, historia, r in citadas:
        if r not in ignoradas and r + "/" not in ignoradas:
            (bajo if historia else alto if re.search(r"\.\w+$", r) else medio)(f, "Cita `%s`, que no existe" % m, i)

    # Variables
    v = variables(raiz, fs)
    ejemplos = [f for f in fs if re.search(r"(^|/)\.?env\.(example|sample|template|dist)$", f)]
    ej = "\n".join(texto(raiz / f) for f in ejemplos)
    if v and not ejemplos:
        medio(".env.example", "No existe y el código usa %d variables: %s" % (len(v), ", ".join(sorted(v)[:8])))
    elif v:
        falta = [k for k in sorted(v) if not re.search(r"^\s*#?\s*%s\s*=" % k, ej, re.M)]
        if falta:
            medio(ejemplos[0], "Faltan %d variables que el código usa: %s" % (len(falta), ", ".join(falta[:12])))
        sobra = [k for k in re.findall(r"^\s*([A-Z][A-Z0-9_]+)\s*=", ej, re.M) if k not in v and not any(re.search(r"\b%s\b" % k, texto(raiz / f)) for f in fs if f not in ejemplos and not f.endswith(".md"))]
        if sobra:
            bajo(ejemplos[0], "Variables que nada usa: " + ", ".join(sobra[:12]))
    for f in fs:
        if re.search(r"(^|/)\.env(\.(local|production|development))?$", f) and git(raiz, "ls-files", "--", f).strip():
            alto(f, "Archivo de entorno versionado en git. Sácalo del repo y cambia sus credenciales")

    # Memoria
    if any(f.startswith("memory/") for f in fs):
        for f in ("memory/STATE.md", "memory/DISCOVERIES.md", "memory/BACKLOG.md"):
            if f not in T:
                medio(f, "Falta")
        est = T.get("memory/STATE.md", "")
        for t, c in secciones(est):
            if re.search("completado", t, re.I) and len(items(c)) > 10:
                bajo("memory/STATE.md", "%d hitos en Completado: deja los últimos 10" % len(items(c)))
        m = re.search(r"\d{4}-\d{2}-\d{2}", est)
        if est and not m:
            medio("memory/STATE.md", "No dice cuándo se actualizó")
        elif m:
            n = git(raiz, "rev-list", "--count", "--since=%sT23:59:59" % m.group(), "HEAD").strip()
            if n.isdigit() and int(n) >= 15:
                medio("memory/STATE.md", "%s commits desde su última actualización (%s)" % (n, m.group()))
        for f in ("memory/DISCOVERIES.md", "memory/BACKLOG.md"):
            its = [x for _, x in items(T.get(f, ""))]
            sin = [x for x in its if not partir_registro(x)[0] and "YYYY" not in x]
            if sin:
                bajo(f, "%d entradas sin fecha" % len(sin))
            hechos = [x for e, x in items(T.get(f, "")) if e in ("x", "X")]
            if hechos:
                bajo(f, "%d tareas hechas siguen en la lista" % len(hechos))
            if T.get(f, "").count("\n") > 200:
                medio(f, "Más de 200 líneas: archiva lo resuelto en memory/archivo/")

    # Documentos atrasados: el código que citan cambió mucho después
    for f in vivos:
        if f.startswith(("memory/", "audit/")) or f == "docs/DECISIONS.md":
            continue
        citas = {m.rstrip("/") for m in re.findall(r"`([\w@.()\[\]-]+(?:/[\w@.()\[\]-]+)+/?)`", T[f])} & todos
        ult = git(raiz, "log", "-1", "--format=%H", "--", f).strip()
        if citas and ult:
            n = git(raiz, "rev-list", "--count", ult + "..HEAD", "--", *sorted(citas)).strip()
            if n.isdigit() and int(n) >= 10:
                medio(f, "Lo que cita cambió en %s commits desde la última edición del documento" % n)

    h = list(dict.fromkeys(h))
    print("%d documentos revisados: %d hallazgos altos, %d medios, %d bajos" % (len(vivos), *(sum(x[0] == n for x in h) for n in (0, 1, 2))))
    for n, tit in ((0, "Altos"), (1, "Medios"), (2, "Bajos")):
        g = [x for x in h if x[0] == n]
        if g:
            print("\n## " + tit)
            for _, f, t in sorted(g, key=lambda x: x[1]):
                print("- %s: %s" % (f, t))
    if ci and any(x[0] == 0 for x in h):
        sys.exit(1)


if __name__ == "__main__":
    main()
