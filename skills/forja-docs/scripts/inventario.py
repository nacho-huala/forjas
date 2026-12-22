#!/usr/bin/env python3
"""Primer mapa de un repo que ya existe, para documentarlo sin leerlo entero. Solo lee.

Uso: inventario.py [RAIZ]
Muestra tecnologías, comandos, carpetas, zonas que más cambian, variables de entorno (solo nombres),
esquemas de base de datos, documentos y marcas TODO/FIXME. Todo es pista: confírmalo antes de escribirlo.
"""
import json
import re
import signal
import subprocess
import sys
from collections import Counter
from pathlib import Path

OMITIR = {"node_modules", ".git", ".venv", "venv", "dist", "build", ".next", "out", "coverage", "__pycache__", "vendor", "target",
          ".turbo", ".cache", ".mypy_cache", ".pytest_cache", ".ruff_cache", "site-packages", ".idea", ".vscode", "bin", "obj", "graphify-out"}
CODIGO = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".cs", ".rb", ".php", ".sql", ".vue", ".svelte", ".kt"}
AMB = [r"process\.env\.([A-Z][A-Z0-9_]{2,})", r"process\.env\[['\"]([A-Z][A-Z0-9_]{2,})", r"import\.meta\.env\.([A-Z][A-Z0-9_]{2,})",
       r"os\.environ(?:\.get\(|\[)\s*['\"]([A-Z][A-Z0-9_]{2,})", r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]{2,})", r"Environment\.GetEnvironmentVariable\(\"([A-Z][A-Z0-9_]{2,})"]
DEL_SISTEMA = {"NODE_ENV", "PATH", "HOME", "CI", "PORT", "PWD", "USER", "TZ", "VERCEL", "VERCEL_ENV", "VERCEL_URL", "NEXT_RUNTIME"}


if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # permite `| head`


def git(raiz, *a):
    try:
        return subprocess.run(["git", "-C", str(raiz), *a], capture_output=True, text=True, timeout=60, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def archivos(raiz):
    """Lo que git conoce (respeta .gitignore); sin git, recorre la carpeta."""
    s = git(raiz, "ls-files", "-co", "--exclude-standard", "-z")
    ls = [x for x in s.split("\0") if x] if s else [p.relative_to(raiz).as_posix() for p in raiz.rglob("*") if p.is_file()]
    return sorted(f for f in ls if not set(f.split("/")[:-1]) & OMITIR and (raiz / f).is_file())


def texto(p, tope=600_000):
    try:
        return p.read_text(encoding="utf-8", errors="ignore") if p.stat().st_size <= tope else ""
    except OSError:
        return ""


def comandos(raiz, fs):
    """{origen: {nombre: orden}}"""
    r = {}
    for f in fs:
        n = f.split("/")[-1]
        if f.count("/") > 3:
            continue
        if n == "package.json":
            try:
                s = json.loads(texto(raiz / f)).get("scripts", {})
            except (ValueError, AttributeError):
                continue
            if s:
                r[f] = s
        elif n in ("Makefile", "makefile", "justfile"):
            r[f] = {m: "" for m in re.findall(r"^([a-zA-Z][\w-]*)\s*:(?!=)", texto(raiz / f), re.M)}
        elif n == "pyproject.toml":
            m = re.search(r"^\[(?:project\.scripts|tool\.poe\.tasks|tool\.pdm\.scripts)\]\n(.*?)(?=^\[|\Z)", texto(raiz / f), re.M | re.S)
            if m:
                r[f] = dict(re.findall(r'^([\w-]+)\s*=\s*"?([^"\n]*)', m.group(1), re.M))
    return r


def variables(raiz, fs):
    """{nombre: primer archivo que la usa}. Incluye campos de Settings de pydantic."""
    v = {}
    for f in fs:
        if Path(f).suffix not in CODIGO or re.search(r"(^|/)(tests?|__tests__|e2e)/|\.(test|spec)\.", f):
            continue
        t = texto(raiz / f)
        for rx in AMB:
            for m in re.findall(rx, t):
                v.setdefault(m, f)
        for m in re.finditer(r"class \w+\(.*BaseSettings.*\):\n((?:[ \t]+.*\n|\n)+)", t):
            pre = re.search(r"env_prefix\s*=\s*['\"](\w*)", m.group(1))
            for c in re.findall(r"^(?: {4}|\t)([a-zA-Z]\w+)\s*:\s*(?!ClassVar)", m.group(1), re.M):
                if c != "model_config":
                    v.setdefault(((pre.group(1) if pre else "") + c).upper(), f)
    return {k: x for k, x in v.items() if k not in DEL_SISTEMA and not re.match(r"(GITHUB|GIT|RUNNER|PYTHON|npm)_|PYTHONPATH", k)}


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    raiz = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not raiz.is_dir():
        sys.exit("No existe la carpeta %s" % raiz)
    fs = archivos(raiz)
    tx = lambda f: texto(raiz / f)
    print("# Inventario de %s\n%d archivos, %d de código" % (raiz.name, len(fs), sum(Path(f).suffix in CODIGO for f in fs)))

    print("\n## Tecnologías declaradas")
    for f in fs:
        n = f.split("/")[-1]
        if n == "package.json" and f.count("/") <= 3:
            try:
                d = json.loads(tx(f))
            except ValueError:
                continue
            deps = {**d.get("dependencies", {}), **d.get("devDependencies", {})}
            print("- %s: %s" % (f, ", ".join("%s %s" % x for x in list(deps.items())[:24]) + (" y %d más" % (len(deps) - 24) if len(deps) > 24 else "") or "sin dependencias"))
        elif n in ("pyproject.toml", "requirements.txt", "go.mod", "Cargo.toml", "Gemfile", "composer.json", "pom.xml") and f.count("/") <= 3:
            ds = re.findall(r"^\s*[\"']?([A-Za-z][\w.\[\]-]+\s*(?:[=<>~!^]=?|@)[^\"'#;\n]*)", tx(f), re.M) if n in ("pyproject.toml", "requirements.txt") else []
            ds = [x.strip(" ,") for x in ds if not re.match(r"(name|version|description|readme|line-length|target|requires|build|python)\b", x)]
            print("- %s: %s" % (f, ", ".join(ds[:24]) or "revisar"))
        elif re.match(r"(Dockerfile|docker-compose|compose)(\.|$)", n) or f.startswith(".github/workflows/"):
            print("- " + f)

    print("\n## Comandos")
    for f, c in comandos(raiz, fs).items():
        print("- %s: %s" % (f, "; ".join("%s%s" % (k, " (%s)" % str(v)[:60] if v else "") for k, v in list(c.items())[:20])))

    print("\n## Carpetas con código (archivos)")
    c = Counter("/".join(f.split("/")[:-1][:3]) or "." for f in fs if Path(f).suffix in CODIGO)
    for k, n in c.most_common(25):
        print("- %s: %d" % (k, n))

    log = git(raiz, "log", "--since=12 months ago", "--name-only", "--format=")
    if log:
        cam = Counter(l for l in log.split("\n") if Path(l).suffix in CODIGO and (raiz / l).is_file())
        print("\n## Lo que más cambió en 12 meses (dónde más rinde documentar)")
        for k, n in cam.most_common(12):
            print("- %s: %d" % (k, n))

    print("\n## Entradas y contratos")
    pistas = [("Rutas HTTP", r"@\w+\.(?:get|post|put|patch|delete|route)\(|\b(?:app|router)\.(?:get|post|put|patch|delete)\(|@(?:Get|Post|Put|Patch|Delete)\(|\bpath\(\s*['\"]"),
              ("Tareas y colas", r"@\w*\.?(?:shared_)?task\b|new Worker\(|@Processor\(|@Cron\("),
              ("Servicios externos", r"\b(?:httpx|requests)\.(?:get|post|Client|AsyncClient)|fetch\(\s*['\"`]https?://|boto3\.client|new Stripe\(|smtplib|paho\.mqtt")]
    for nom, rx in pistas:
        k = Counter()
        for f in fs:
            if Path(f).suffix in CODIGO and not re.search(r"(^|/)tests?/|\.(test|spec)\.", f):
                x = len(re.findall(rx, tx(f)))
                if x:
                    k[f] = x
        if k:
            print("- %s: %d, sobre todo en %s" % (nom, sum(k.values()), ", ".join("%s (%d)" % x for x in k.most_common(6))))

    print("\n## Base de datos")
    db = [f for f in fs if f.endswith((".dbml", "schema.prisma", "alembic.ini")) or re.search(r"(^|/)(migrations|alembic/versions|drizzle)/", f)]
    mod = [f for f in fs if f.endswith((".py", ".ts")) and re.search(r"__tablename__|models\.Model\)|@Entity\(|pgTable\(|mysqlTable\(|sqliteTable\(", tx(f))]
    for f in [f for f in db if not re.search(r"(migrations|versions|drizzle)/", f)]:
        print("- " + f)
    for k, n in Counter("/".join(f.split("/")[:-1]) for f in db if re.search(r"(migrations|versions|drizzle)/", f)).most_common(8):
        print("- %s: %d migraciones o auxiliares" % (k, n))
    if mod:
        print("- Modelos: " + ", ".join(mod[:12]) + ("…" if len(mod) > 12 else ""))

    print("\n## Variables de entorno usadas (solo nombres)")
    v = variables(raiz, fs)
    ej = "\n".join(tx(f) for f in fs if re.search(r"(^|/)\.env\.(example|sample|template|dist)$|(^|/)env\.example$", f))
    for k in sorted(v):
        print("- %s (%s)%s" % (k, v[k], "" if re.search(r"^\s*#?\s*%s\s*=" % k, ej, re.M) else "  ← falta en .env.example"))

    print("\n## Documentos")
    for f in fs:
        if f.endswith((".md", ".mdx", ".rst")) and not f.startswith("docs/sitio/"):
            fecha = git(raiz, "log", "-1", "--format=%cs", "--", f).strip()
            print("- %s (%d líneas%s)" % (f, tx(f).count("\n") + 1, ", " + fecha if fecha else ""))

    marcas = [(f, i, l.strip()) for f in fs if Path(f).suffix in CODIGO for i, l in enumerate(tx(f).split("\n"), 1) if re.search(r"(#|//|--|/?\*)\s*(TODO|FIXME|HACK|XXX)\b", l)]
    if marcas:
        print("\n## Marcas en el código: %d (candidatas a BACKLOG, no todas vigentes)" % len(marcas))
        for f, i, l in marcas[:30]:
            print("- %s:%d %s" % (f, i, l[:110]))


if __name__ == "__main__":
    main()
