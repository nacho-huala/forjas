#!/usr/bin/env python3
"""Qué necesita un repo para correr, visto desde su código. Solo lee.

Uso: mirar_proyecto.py [RAIZ]
Busca por patrones: es una pista para la entrevista, no una conclusión. No muestra valores de claves.
"""
import re
import signal
import subprocess
import sys
from pathlib import Path

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)

OMITIR = {"node_modules", ".git", ".venv", "venv", "dist", "build", ".next", "out", "coverage", "__pycache__", "vendor", "site-packages", "graphify-out"}
PRUEBA = re.compile(r"(^|/)(tests?|__tests__|docs?|examples?|audit|memory)/|\.(test|spec)\.|(^|/)test_", re.I)
FUENTE = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".toml", ".json", ".yml", ".yaml", ".txt", ".prisma", ".example", ".env", ".cfg", ".ini"}
SEÑALES = [
    # clave, título, patrón, qué implica
    ("sqlite", "SQLite en archivo", r"sqlite:///|import sqlite3|better-sqlite3|aiosqlite|provider\s*=\s*\"sqlite\"|django\.db\.backends\.sqlite3|node:sqlite",
     "Necesita disco persistente y una sola máquina. No sirve en funciones ni contenedores sin volumen."),
    ("postgres", "PostgreSQL", r"postgres(ql)?(\+\w+)?://|psycopg|asyncpg|\"pg\"|provider\s*=\s*\"postgresql\"|backends\.postgresql", "Base administrada o propia. Desde funciones, usar un pool."),
    ("timescale", "TimescaleDB", r"create_hypertable|timescaledb", "Confirma que el proveedor ofrezca la extensión en la versión que usas."),
    ("mysql", "MySQL o MariaDB", r"mysql(\+\w+)?://|mysql2|pymysql|backends\.mysql", "Base administrada o propia."),
    ("mssql", "SQL Server", r"mssql(\+\w+)?://|pyodbc|\"mssql\"|\"tedious\"", "Azure SQL, o servidor con licencia. Mira forja-db."),
    ("mongo", "MongoDB", r"mongodb(\+srv)?://|\"mongoose\"|pymongo", "Atlas o servidor propio."),
    ("supabase", "Supabase", r"@supabase/|from supabase", "Ya hay dependencia de sus servicios: revisa si usa auth, archivos o tiempo real."),
    ("redis", "Redis o Valkey", r"rediss?://|\"ioredis\"|import redis|\"redis\"", "Una pieza más que mantener o pagar."),
    ("cola", "Trabajos en segundo plano", r"\bcelery\b|\"bullmq\"|dramatiq|\barq\b|\brq\b.*Queue|@nestjs/bull|pg-boss", "Necesita un proceso siempre encendido además del web."),
    ("horario", "Tareas programadas", r"apscheduler|node-cron|@nestjs/schedule|celery\.schedules|croner", "Con más de una copia del proceso se ejecutan repetidas."),
    ("vivo", "Conexión permanente", r"socket\.io|websocket|\"ws\"|EventSourceResponse|text/event-stream|streamlit", "Pide un servidor encendido; en funciones hay límites de duración."),
    ("disco", "Escribe archivos en disco", r"MEDIA_ROOT|dest\s*:\s*[\"'][^\"']*upload|multer\(|UPLOAD_(DIR|FOLDER)|UploadFile", "Sin volumen se pierden en cada despliegue. Llévalos a almacenamiento de objetos."),
    ("pesado", "Modelos o navegador", r"\btorch\b|tensorflow|transformers\b|\bonnxruntime\b|puppeteer|playwright-core|chromium\.launch|ffmpeg", "Imagen grande y más memoria. Mídelo antes de elegir plan."),
]
WEB = [("Next.js", r"\"next\"\s*:"), ("Astro", r"\"astro\"\s*:"), ("Vite", r"\"vite\"\s*:"), ("FastAPI", r"\bfastapi\b"), ("Django", r"\bdjango\b"), ("Flask", r"\bflask\b"),
       ("Express", r"\"express\"\s*:"), ("NestJS", r"@nestjs/core"), ("Streamlit", r"\bstreamlit\b"), ("Dash", r"\bdash[=<>~]|import dash\b")]
MANIF = re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|pyproject\.toml|Pipfile)$")
DESP = re.compile(r"(^|/)(Dockerfile[^/]*|(docker-)?compose[^/]*\.ya?ml|vercel\.json|fly\.toml|render\.yaml|railway\.(json|toml)|Procfile|wrangler\.(toml|jsonc?)|Caddyfile|nginx[^/]*\.conf|\.github/workflows/[^/]+)$")


def lista(raiz):
    try:
        s = subprocess.run(["git", "-C", str(raiz), "ls-files", "-z"], capture_output=True, text=True, timeout=60, check=True).stdout
        en_git = [x for x in s.split("\0") if x]
    except (OSError, subprocess.SubprocessError):
        en_git = []
    ls = en_git or [p.relative_to(raiz).as_posix() for p in raiz.rglob("*") if p.is_file()]
    return sorted(f for f in ls if not set(f.split("/")[:-1]) & OMITIR and (raiz / f).is_file()), bool(en_git)


def main():
    if any(x in ("-h", "--help") for x in sys.argv[1:]):
        return print(__doc__)
    raiz = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not raiz.is_dir():
        sys.exit(f"No existe la carpeta {raiz}")
    fs, en_git = lista(raiz)
    textos = {}
    for f in fs:
        p = raiz / f
        nombre = f.rsplit("/", 1)[-1]
        if (p.suffix in FUENTE or nombre.startswith((".env", "Dockerfile", "Procfile"))) and "lock" not in nombre and p.stat().st_size < 400_000:
            textos[f] = p.read_text(encoding="utf-8", errors="ignore")
    manif = "\n".join(t for f, t in textos.items() if MANIF.search(f))
    manif += "\n".join(m for f, t in textos.items() if f.endswith(".py") and not PRUEBA.search(f) for m in re.findall(r"^\s*(?:from|import)\s+\w+", t, re.M))
    print(f"# Qué necesita {raiz.name} para correr\n\n{len(fs)} archivos. Pistas por patrón: confírmalas en el código.\n")
    print("**Tecnologías:** " + (", ".join(n for n, r in WEB if re.search(r, manif, re.I)) or "sin manifiesto reconocido"))
    print("**Despliegue ya escrito:** " + (", ".join(f for f in fs if DESP.search(f)) or "nada"))
    print("\n| Señal | Dónde | Qué implica |\n|---|---|---|")
    vistas = set()
    for k, titulo, r, implica in SEÑALES:
        d = [f for f, t in textos.items() if not PRUEBA.search(f) and re.search(r, t, re.I if k != "disco" else 0)]
        if d:
            vistas.add(k)
            print(f'| {titulo} | {", ".join(f"`{x}`" for x in d[:3])}{f" y {len(d) - 3} más" if len(d) > 3 else ""} | {implica} |')
    if not vistas:
        print("| Ninguna | | Puede ser un sitio estático o usar algo que este script no conoce. |")
    env = sorted({m for f, t in textos.items() if not PRUEBA.search(f) for m in re.findall(
        r"(?:process\.env\.|process\.env\[['\"]|import\.meta\.env\.|os\.environ\[['\"]|os\.environ\.get\(['\"]|os\.getenv\(['\"])([A-Z][A-Z0-9_]{2,})", t)} - {"NODE_ENV"})
    if env:
        print("\n**Variables que lee el código (solo nombres):** " + ", ".join(env[:40]))
    alertas = []
    if en_git:
        alertas += [f"`{f}` está en git: puede tener claves. Si las tiene, cámbialas; borrarlo no basta." for f in fs
                    if re.search(r"(^|/)\.env(\.|$)", f) and not re.search(r"example|sample|template|ejemplo", f)]
        alertas += [f"`{f}` está en git: una base con datos no va en el repositorio." for f in fs if re.search(r"\.(sqlite3?|db)$", f)]
    choque = {"sqlite", "disco", "cola", "horario", "vivo"} & vistas
    if choque:
        alertas.append("Tal como está, no calza con un alojamiento solo de funciones: " + ", ".join(t for k, t, *_ in SEÑALES if k in choque).lower() + ".")
    if "sqlite" in vistas and ({"postgres", "mysql", "mssql"} & vistas):
        alertas.append("Hay SQLite y otra base. Confirma cuál se usa en producción.")
    if alertas:
        print("\n## Atención\n" + "\n".join("- " + x for x in alertas))


if __name__ == "__main__":
    main()
