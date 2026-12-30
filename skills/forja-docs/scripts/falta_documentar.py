#!/usr/bin/env python3
"""Compara lo que cambió en el código con lo que se documentó, y dice qué documento quedó atrás. Solo lee.

Uso: falta_documentar.py [RAIZ] [--desde REF] [--ci] [--hook]
  --desde   punto de partida. Por defecto, el último commit que tocó memory/STATE.md
  --ci      termina con 1 si falta algo
  --hook    para el evento Stop de Claude Code: avisa una sola vez por cada conjunto de pendientes

Mira nombres de archivo, no intenciones: un cambio menor puede no necesitar documentación. Decide tú.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventario import CODIGO, git, texto  # noqa: E402

PRUEBA = re.compile(r"(^|/)(tests?|__tests__|e2e|fixtures)/|\.(test|spec|stories)\.|(^|/)test_[^/]+\.py$|(^|/)conftest\.py$")
GENERADO = re.compile(r"^docs/sitio/|(^|/)(node_modules|dist|build|\.next)/|\.lock$|(^|/)(package-lock\.json|pnpm-lock\.yaml|uv\.lock)$")
# (qué cambió, qué documento lo refleja, aviso, forja que lo sabe)
REGLAS = [
    (r"(^|/)(migrations|alembic/versions|drizzle)/.+\.(py|sql|ts|js)$|(^|/)schema\.prisma$", r"^docs/db/", "Cambió el esquema de la base: regenera `docs/db/esquema.dbml` y revisa los grupos", "forja-db"),
    (r"(^|/)(docker-compose|compose)[^/]*\.ya?ml$|(^|/)Dockerfile", r"^(README|CLAUDE|AGENTS)\.md$|^docs/ARCHITECTURE\.md$", "Cambió cómo se levanta el proyecto: comprueba README y `docs/ARCHITECTURE.md`", "forja-docs"),
    (r"(^|/)(vercel\.json|fly\.toml|render\.yaml|railway\.(json|toml)|wrangler\.(toml|jsonc?)|Caddyfile|litestream\.yml)$|^\.github/workflows/[^/]*deploy", r"^docs/DESPLIEGUE\.md$", "Cambió el despliegue: actualiza `docs/DESPLIEGUE.md`", "forja-deploy"),
    (r"(^|/)\.env\.(example|sample|template)$", r"^README\.md$|^docs/", "Cambiaron las variables de entorno: actualiza la tabla de configuración", "forja-docs"),
    (r"(^|/)(design_system|design-system)/(tokens|theme)|(^|/)(tokens|theme)[\w.-]*\.css$", r"(^|/)(DESIGN|README)\.md$", "Cambiaron los tokens de diseño: actualiza `DESIGN.md` o el README del sistema", "forja-ui-ux"),
    (r"(^|/)(auth|security|permissions?|guards?|policies|seguridad|permisos)[\w-]*(/|\.(py|ts|js)$)", r"^docs/(DECISIONS|ARCHITECTURE)\.md$", "Cambió autenticación o permisos: registra la decisión y revisa el flujo de acceso", "forja-backend"),
]


def analizar(raiz, desde=None):
    def salida(*a):
        return [x for x in git(raiz, *a).split("\n") if x]
    if not salida("rev-parse", "--git-dir"):
        return None
    base = desde or next((c[0] for c in (salida("log", "-1", "--format=%H", "--", p) for p in ("memory/STATE.md", "docs", "CLAUDE.md")) if c), None)
    if desde and not salida("rev-parse", "--verify", desde + "^{commit}"):
        sys.exit("No existe la referencia %s" % desde)
    hay = bool(salida("rev-parse", "--verify", "HEAD"))
    nuevos = salida("ls-files", "-o", "--exclude-standard")
    cambios = (salida("diff", "--name-only", base) if base else salida("ls-files") if hay else []) + nuevos + ([] if hay else salida("ls-files"))
    cambios = sorted({c for c in cambios if not GENERADO.search(c)})
    codigo = [c for c in cambios if Path(c).suffix in CODIGO and not PRUEBA.search(c)]
    res = []
    for que, doc, aviso, forja in REGLAS:
        t = [c for c in cambios if re.search(que, c) and not PRUEBA.search(c)]
        if t and not any(re.search(doc, c) for c in cambios):
            res.append((aviso, t[:3], forja))
    # package.json y pyproject cambian por muchas razones: solo importan comandos y dependencias directas.
    for f in [c for c in cambios if c.split("/")[-1] in ("package.json", "Makefile", "pyproject.toml", "requirements.txt")]:
        d = git(raiz, "diff", "-U0", base, "--", f) if base else ""
        if re.search(r'^[+-]\s*("[\w:-]+": "[^"]*(?:\s|&&)|[a-z][\w-]*:(?!=))', d, re.M) and not {"README.md", "CLAUDE.md", "AGENTS.md"} & set(cambios):
            res.append(("Cambiaron comandos del proyecto: comprueba README y CLAUDE.md", [f], "forja-docs"))
    # Documentos que citan archivos cambiados y no se tocaron.
    borrados = set(salida("diff", "--name-only", "--diff-filter=DR", base)) if base else set()
    for p in [raiz / n for n in ("README.md", "CLAUDE.md", "AGENTS.md")] + sorted((raiz / "docs").rglob("*.md")):
        r = p.relative_to(raiz).as_posix()
        if not p.is_file() or r in cambios or r == "docs/DECISIONS.md" or r.startswith("docs/sitio/"):
            continue
        citas = {m.rstrip("/") for m in re.findall(r"`([\w@.()\[\]-]+(?:/[\w@.()\[\]-]+)+/?)`", texto(p))}
        ya_no = sorted(c for c in citas if c in borrados and not (raiz / c).exists())
        if ya_no:
            res.append(("`%s` cita archivos que ya no existen" % r, ya_no[:3], "forja-docs"))
        elif r.startswith(("docs/flujos/", "docs/ARCHITECTURE")):
            t = sorted(c for c in codigo if c in citas)
            if t:
                res.append(("`%s` describe código que cambió: confirma que siga siendo cierto" % r, t[:3], "forja-docs"))
    if codigo and "memory/STATE.md" not in cambios:
        n = len(codigo)
        if (raiz / "memory/STATE.md").exists():
            res.append(("%d archivo%s de código cambi%s desde el último checkpoint: actualiza `memory/STATE.md`" % (n, "s" * (n > 1), "aron" if n > 1 else "ó"), codigo[:3], "forja-docs"))
        elif n >= 5:
            res.append(("El proyecto no tiene `memory/STATE.md`: créalo con el modo Iniciar o Documentar lo existente", [], "forja-docs"))
    return dict(base=(base or "")[:9], codigo=len(codigo), faltan=res)


def main():
    arg = sys.argv[1:]
    if arg and arg[0] in ("-h", "--help"):
        sys.exit(__doc__)
    desde = None
    if "--desde" in arg:
        i = arg.index("--desde")
        if i + 1 >= len(arg):
            sys.exit("--desde necesita una referencia de git")
        desde = arg[i + 1]
        del arg[i:i + 2]
    hook, ci = "--hook" in arg, "--ci" in arg
    rutas = [a for a in arg if not a.startswith("--")]
    entrada = {}
    if hook:
        try:
            entrada = json.load(sys.stdin)
        except ValueError:
            pass
        if entrada.get("stop_hook_active"):
            return
    top = git(rutas[0] if rutas else entrada.get("cwd") or ".", "rev-parse", "--show-toplevel").strip()
    if not top:
        if hook:
            return
        sys.exit("Esta carpeta no es un repositorio de git")
    raiz = Path(top)
    r = analizar(raiz, desde)
    lineas = ["- %s%s. Sabe: %s" % (a, " (%s)" % ", ".join(t) if t else "", f) for a, t, f in r["faltan"]]
    if hook:
        # Solo interrumpe si hay algo más que el recordatorio de STATE.md, o si ya se acumuló trabajo.
        if not r["faltan"] or len(r["faltan"]) == 1 and r["codigo"] < 8:
            return
        marca = raiz / git(raiz, "rev-parse", "--git-dir").strip() / "forja-docs-aviso"
        firma = hashlib.sha256("\n".join(sorted(a for a, _, _ in r["faltan"])).encode()).hexdigest()
        if marca.is_file() and marca.read_text() == firma:
            return
        marca.write_text(firma)
        print(json.dumps({"decision": "block", "reason": "Documentación pendiente según forja-docs:\n%s\nSi el trabajo sigue en curso o el cambio no lo amerita, dilo en una línea y termina. Si no, haz el checkpoint de forja-docs." % "\n".join(lineas)}, ensure_ascii=False))
        return
    print("Desde %s: %d archivos de código cambiados." % (r["base"] or "el inicio", r["codigo"]))
    print("\n".join(["Falta documentar:"] + lineas) if lineas else "La documentación acompaña a los cambios.")
    if ci and lineas:
        sys.exit(1)


if __name__ == "__main__":
    main()
