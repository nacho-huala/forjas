#!/usr/bin/env python3
"""Busca riesgos frecuentes en backends Python y JavaScript/TypeScript. Solo lee.

Uso: auditar_backend.py PROYECTO [--md F] [--json F]
En Python analiza el árbol sintáctico; en JavaScript, el texto. Cada hallazgo es una pista:
se confirma leyendo el archivo. Lo que no aparece aquí (permisos por objeto, reglas de negocio,
orden de middlewares) hay que revisarlo a mano.
"""
import argparse
import ast
import json
import os
import re
import sys
from collections import Counter

IGNORAR = {"node_modules", ".git", "dist", "build", "out", ".next", "coverage", "venv", ".venv", "env", "__pycache__",
           "site-packages", ".tox", ".mypy_cache", "vendor", "audit", ".claude", ".agents"}
JS = {".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"}
SEV = {"alta": 0, "media": 1, "baja": 2}
REGLAS = {
    "secreto-en-codigo": ("alta", "Posible secreto en el código: rótalo y muévelo a un gestor"),
    "jwt-sin-verificar": ("alta", "JWT decodificado sin verificar firma, algoritmo o vencimiento"),
    "sql-concatenado": ("alta", "SQL armado con texto: usa parámetros"),
    "ejecucion-dinamica": ("alta", "eval, pickle, yaml inseguro o shell con datos variables"),
    "cors-abierto": ("alta", "CORS admite cualquier origen junto con credenciales, o lo refleja"),
    "tls-desactivado": ("alta", "Verificación de certificados desactivada"),
    "depuracion-activa": ("alta", "Modo de depuración activo en el código"),
    "bloqueo-en-async": ("alta", "Llamada bloqueante dentro de async: detiene todas las solicitudes del proceso"),
    "hash-debil": ("alta", "Contraseña con un hash rápido: usa Argon2id"),
    "azar-inseguro": ("alta", "Token o código con un generador predecible"),
    "asignacion-masiva": ("media", "El cuerpo de la solicitud llega completo al modelo: lista los campos"),
    "http-sin-plazo": ("media", "Llamada HTTP saliente sin tiempo máximo"),
    "csrf-exento": ("media", "Protección CSRF desactivada: solo válido si no se autentica con cookies"),
    "cookie-insegura": ("media", "Cookie sin HttpOnly o Secure"),
    "proxy-sin-limite": ("media", "Confía en cualquier proxy: la IP del cliente se puede falsificar"),
    "esquema-automatico": ("media", "El ORM modifica el esquema al arrancar: usa migraciones"),
    "error-expuesto": ("media", "Devuelve el mensaje o la traza del error al cliente"),
    "excepcion-silenciada": ("baja", "Error ignorado sin registrarlo"),
    "paquete-a-revisar": ("media", "Dependencia abandonada, obsoleta o con una trampa conocida"),
    "sin-version-fijada": ("baja", "No hay archivo de bloqueo de dependencias"),
}
PAQUETES = {
    "csurf": "archivado; usa la comprobación de origen o csrf-csrf",
    "arctic": "sin soporte; usa openid-client",
    "express-mongo-sanitize": "incompatible con Express 5; valida con un esquema",
    "request": "abandonado; usa fetch",
    "crypto-js": "sin mantenimiento; usa node:crypto",
    "arq": "solo mantenimiento; evalúa Taskiq, Dramatiq o Celery",
    "aioredis": "integrado en redis-py; usa redis.asyncio o valkey.asyncio",
    "flask-talisman": "sin versiones desde 2023; las cabeceras se fijan en after_request",
    "django-ratelimit": "sin versiones desde 2023",
}
SECRETO = re.compile(
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{36}\b|\bsk_live_[A-Za-z0-9]{16,}|"
    r"\bxox[abpr]-[A-Za-z0-9-]{20,}|(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)(?:\+\w+)?://[^\s:/@\"'{}$]+:(?!password|pass|changeme|postgres|guest|user|xxx)[^\s@\"'{}$]{6,}@(?!localhost|127\.|db\b)")
NOMBRE_SECRETO = re.compile(r"(?i)(secret|secret_?key|password|passwd|api_?key|private_?key|access_?token)$")
RELLENO = re.compile(r"(?i)change|example|ejemplo|your|xxx|test|dummy|placeholder|local|^\W*$|\$\{|<|\s")


class Py(ast.NodeVisitor):
    BLOQUEA = {"time.sleep", "os.system", "subprocess.run", "subprocess.call", "subprocess.check_output", "urllib.request.urlopen"}

    def __init__(self, anotar):
        self.a, self.pila = anotar, []

    @staticmethod
    def nombre(n):
        partes = []
        while isinstance(n, ast.Attribute):
            partes.append(n.attr)
            n = n.value
        if isinstance(n, ast.Name):
            partes.append(n.id)
        return ".".join(reversed(partes))

    def visit_AsyncFunctionDef(self, n):
        self.pila.append(True); self.generic_visit(n); self.pila.pop()

    def visit_FunctionDef(self, n):
        for d in n.decorator_list:
            if self.nombre(d).endswith("csrf_exempt"):
                self.a("csrf-exento", n.lineno, "@csrf_exempt %s" % n.name)
        self.pila.append(False); self.generic_visit(n); self.pila.pop()

    visit_Lambda = lambda self, n: (self.pila.append(False), self.generic_visit(n), self.pila.pop())

    def visit_ExceptHandler(self, n):
        amplio = n.type is None or self.nombre(n.type) in ("Exception", "BaseException")
        if amplio and all(isinstance(x, ast.Pass) for x in n.body):
            self.a("excepcion-silenciada", n.lineno, "except: pass")
        self.generic_visit(n)

    @staticmethod
    def es_armado(x):
        if isinstance(x, ast.JoinedStr):
            return any(isinstance(v, ast.FormattedValue) for v in x.values)
        if isinstance(x, ast.BinOp) and isinstance(x.op, (ast.Add, ast.Mod)):
            hojas = [h for h in ast.walk(x) if isinstance(h, ast.Constant) and isinstance(h.value, str)]
            return bool(hojas) and any(isinstance(h, (ast.Name, ast.Attribute, ast.Call)) for h in ast.walk(x))
        return isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "format"

    def visit_Assign(self, n):
        for t in n.targets:
            nom = self.nombre(t)
            if isinstance(n.value, ast.Constant):
                v = n.value.value
                if isinstance(v, str) and len(v) >= 12 and NOMBRE_SECRETO.search(nom) and not RELLENO.search(v):
                    self.a("secreto-en-codigo", n.lineno, "%s = …" % nom)
                if nom == "DEBUG" and v is True:
                    self.a("depuracion-activa", n.lineno, "DEBUG = True")
                if nom in ("CORS_ALLOW_ALL_ORIGINS", "CORS_ORIGIN_ALLOW_ALL") and v is True:
                    self.a("cors-abierto", n.lineno, nom)
                if nom in ("SESSION_COOKIE_SECURE", "SESSION_COOKIE_HTTPONLY", "CSRF_COOKIE_SECURE") and v is False:
                    self.a("cookie-insegura", n.lineno, nom)
                if nom == "fields" and v == "__all__":
                    self.a("asignacion-masiva", n.lineno, 'fields = "__all__"')
        self.generic_visit(n)

    def visit_Call(self, n):
        nom, ult = self.nombre(n.func), ""
        ult = n.func.attr if isinstance(n.func, ast.Attribute) else nom
        kw = {k.arg: k.value for k in n.keywords}
        val = lambda k: kw[k].value if k in kw and isinstance(kw[k], ast.Constant) else None
        en_async = bool(self.pila and self.pila[-1])
        http = re.match(r"(requests|httpx2?)\.(get|post|put|patch|delete|request|head)$", nom)
        if en_async and (nom in self.BLOQUEA or http):
            self.a("bloqueo-en-async", n.lineno, nom + "()")
        if nom.startswith("requests.") and http and "timeout" not in kw and None not in kw:
            self.a("http-sin-plazo", n.lineno, nom + "()")
        if val("timeout") is None and "timeout" in kw and isinstance(kw["timeout"], ast.Constant) and nom.startswith(("requests.", "httpx.", "httpx2.")):
            self.a("http-sin-plazo", n.lineno, nom + "(timeout=None)")
        if val("verify") is False and nom.startswith(("requests.", "httpx.", "httpx2.")):
            self.a("tls-desactivado", n.lineno, nom + "(verify=False)")
        if ult in ("execute", "executemany", "raw", "text", "fetch", "fetchrow", "fetchval", "RawSQL", "extra") and n.args and self.es_armado(n.args[0]):
            if re.search(r"(?i)\b(select|insert|update|delete|where|from|set|order by)\b", ast.unparse(n.args[0])):
                self.a("sql-concatenado", n.lineno, ast.unparse(n.args[0])[:90])
        if nom in ("jwt.decode", "decode") and "options" in kw and "'verify_signature': False" in ast.unparse(kw["options"]) or nom == "jwt.decode" and val("verify") is False:
            self.a("jwt-sin-verificar", n.lineno, "verify_signature=False")
        elif nom == "jwt.decode" and "algorithms" not in kw and len(n.args) < 3 and None not in kw:
            self.a("jwt-sin-verificar", n.lineno, "jwt.decode sin algorithms")
        if nom in ("eval", "exec", "pickle.loads", "pickle.load", "marshal.loads", "os.system"):
            if nom.startswith(("pickle", "marshal")) or not (n.args and isinstance(n.args[0], ast.Constant)):
                self.a("ejecucion-dinamica", n.lineno, nom + "()")
        if nom == "yaml.load" and "Safe" not in ast.unparse(n):
            self.a("ejecucion-dinamica", n.lineno, "yaml.load sin SafeLoader")
        if val("shell") is True and n.args and not isinstance(n.args[0], ast.Constant):
            self.a("ejecucion-dinamica", n.lineno, "shell=True")
        if val("debug") is True and ult in ("run", "FastAPI", "Starlette", "Flask"):
            self.a("depuracion-activa", n.lineno, "%s(debug=True)" % ult)
        if val("allow_credentials") is True and "allow_origins" in kw and "'*'" in ast.unparse(kw["allow_origins"]):
            self.a("cors-abierto", n.lineno, "allow_origins=['*'] con credenciales")
        if ult == "set_cookie" and (val("httponly") is False or val("secure") is False or "httponly" not in kw or "secure" not in kw) and None not in kw:
            self.a("cookie-insegura", n.lineno, "set_cookie")
        if re.match(r"hashlib\.(md5|sha1|sha256|sha512)$", nom) and re.search(r"(?i)passw|contrase|clave_usuario", ast.unparse(n)):
            self.a("hash-debil", n.lineno, ast.unparse(n)[:80])
        if re.match(r"random\.(choice|choices|randint|random|randrange)$", nom) and self.contexto_token(n):
            self.a("azar-inseguro", n.lineno, nom)
        if ult == "create_all" and "metadata" in nom:
            self.a("esquema-automatico", n.lineno, nom)
        if any(k.arg is None and re.search(r"request\.(json|form|data|POST|get_json)|\.model_dump\(\)$", ast.unparse(k.value)) and "request" in ast.unparse(k.value) for k in n.keywords):
            self.a("asignacion-masiva", n.lineno, ast.unparse(n)[:80])
        self.generic_visit(n)

    def contexto_token(self, n):
        return bool(re.search(r"(?i)token|otp|codigo|secret|passw|session", self.lineas[n.lineno - 1]))


CADENA_SQL = r"(?:SELECT|INSERT|UPDATE|DELETE|select|insert into|update|delete from)\b"
REJS = [
    ("sql-concatenado", re.compile(r"\.(?:query|execute|raw|unsafe|\$queryRawUnsafe|\$executeRawUnsafe)\(\s*(?:`[^`]*%s[^`]*\$\{|[\"'][^\"'\n]*%s[^\"'\n]*[\"']\s*\+)" % (CADENA_SQL, CADENA_SQL))),
    ("jwt-sin-verificar", re.compile(r"ignoreExpiration\s*:\s*true|algorithms\s*:\s*\[[^\]]*[\"']none[\"']|\b(?:jwt|jsonwebtoken)\.decode\(|\bdecodeJwt\(")),
    ("ejecucion-dinamica", re.compile(r"(?<![\w.])eval\(|new Function\(|\b(?:exec|execSync)\(\s*(?:`[^`]*\$\{|[\"'][^\"'\n]*[\"']\s*\+)")),
    ("cors-abierto", re.compile(r"cors\(\s*\{[^}]*origin\s*:\s*(?:true|[\"']\*[\"'])[^}]*credentials\s*:\s*true|enableCors\(\s*\{[^}]*origin\s*:\s*true|allow-origin[\"']\s*,\s*req\.", re.I)),
    ("tls-desactivado", re.compile(r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED")),
    ("azar-inseguro", re.compile(r"(?i)(?:token|otp|codigo|secret|session\w*|password)\w*\s*[:=][^;\n]*Math\.random\(")),
    ("hash-debil", re.compile(r"createHash\([\"'](?:md5|sha1|sha256|sha512)[\"']\)\s*\.update\([^)]*(?:passw|contrase)", re.I)),
    ("cookie-insegura", re.compile(r"httpOnly\s*:\s*false|(?<![\w])secure\s*:\s*false")),
    ("proxy-sin-limite", re.compile(r"[\"']trust proxy[\"']\s*,\s*true|trustProxy\s*:\s*true")),
    ("esquema-automatico", re.compile(r"\bsynchronize\s*:\s*true|\.sync\(\s*\{\s*(?:force|alter)\s*:\s*true")),
    ("asignacion-masiva", re.compile(r"(?:create|update|insert|save|assign|updateOne|findByIdAndUpdate)\([^;\n]*(?:\.\.\.\s*req\.body|(?<!\.)\breq\.body\s*[,)]|data\s*:\s*req\.body)")),
    ("error-expuesto", re.compile(r"(?:json|send)\([^;\n]*\b(?:err|error|e)\.(?:stack|message)\b")),
    ("excepcion-silenciada", re.compile(r"catch\s*(?:\(\w*\))?\s*\{\s*\}")),
]


def sin_comentarios(t):
    vacio = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    t = re.sub(r"/\*.*?\*/", vacio, t, flags=re.S)
    return re.sub(r"(?m)(?<![:\"'`\w/])//[^\n]*", vacio, t)


def dependencias(raiz, anotar):
    manifiestos, bloqueo = [], False
    for base, dirs, nombres in os.walk(raiz):
        dirs[:] = [d for d in dirs if d not in IGNORAR]
        bloqueo |= bool({"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "uv.lock", "poetry.lock", "pdm.lock", "Pipfile.lock"} & set(nombres))
        for n in nombres:
            rel = os.path.relpath(os.path.join(base, n), raiz)
            if n == "package.json":
                try:
                    with open(os.path.join(base, n), encoding="utf-8") as f:
                        p = json.load(f)
                except (OSError, ValueError):
                    continue
                d = {**(p.get("dependencies") or {}), **(p.get("devDependencies") or {})}
                manifiestos.append(rel)
                for k, v in d.items():
                    if k in PAQUETES:
                        anotar("paquete-a-revisar", rel, 1, "%s: %s" % (k, PAQUETES[k]))
                    if k == "prisma" and (v in ("latest", "*") or "8." in v and "rc" in v):
                        anotar("paquete-a-revisar", rel, 1, "prisma %s: es la 8, candidata al 2026-12-22 y sin `migrate dev`; fija ^7 si no fue a propósito" % v)
            elif n == "pyproject.toml" or re.match(r"requirements.*\.(txt|in)$", n):
                manifiestos.append(rel)
                with open(os.path.join(base, n), encoding="utf-8", errors="replace") as f:
                    for i, l in enumerate(f, 1):
                        m = re.match(r"\s*[\"']?([A-Za-z0-9_.-]+)", l)
                        k = m.group(1).lower().replace("_", "-") if m else ""
                        if k in PAQUETES:
                            anotar("paquete-a-revisar", rel, i, "%s: %s" % (k, PAQUETES[k]))
                        if "==" in l and "--hash" not in l and n.startswith("requirements"):
                            bloqueo = True
    if manifiestos and not bloqueo:
        anotar("sin-version-fijada", manifiestos[0], 1, "sin lockfile ni versiones exactas")
    return manifiestos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("proyecto")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args()
    raiz = os.path.abspath(a.proyecto)
    if not os.path.isdir(raiz):
        sys.exit("No existe la carpeta: %s" % raiz)
    H, ilegibles, total = [], [], 0

    def anotar(regla, rel, n, muestra):
        H.append({"regla": regla, "severidad": REGLAS[regla][0], "archivo": rel, "linea": n,
                  "muestra": re.sub(r"\s+", " ", str(muestra)).strip()[:120], "prueba": bool(re.search(r"(^|/)(tests?|__tests__|spec|e2e)(/|$)|\.(test|spec)\.|(^|/)(test_|conftest)", rel))})

    for base, dirs, nombres in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR)
        for n in sorted(nombres):
            ext, ruta = os.path.splitext(n)[1], os.path.join(base, n)
            if ext not in JS | {".py"} or re.search(r"\.(min|d)\.\w+$", n):
                continue
            rel = os.path.relpath(ruta, raiz)
            with open(ruta, encoding="utf-8", errors="replace") as f:
                t = f.read()
            total += 1
            for m in SECRETO.finditer(t):
                anotar("secreto-en-codigo", rel, t.count("\n", 0, m.start()) + 1, m.group(0)[:12] + "… (valor oculto)")
            if ext == ".py":
                try:
                    arbol = ast.parse(t)
                except (SyntaxError, ValueError):
                    ilegibles.append(rel)
                    continue
                v = Py(lambda r, l, x, rel=rel: anotar(r, rel, l, x))
                v.lineas = t.split("\n")
                v.visit(arbol)
            else:
                c = sin_comentarios(t)
                for regla, rx in REJS:
                    for m in rx.finditer(c):
                        anotar(regla, rel, c.count("\n", 0, m.start()) + 1, m.group(0))
                for m in re.finditer(r"(?i)\b([\w.]*(?:secret|secret_?key|password|api_?key|private_?key|access_?token))\b[\"']?\s*[:=]\s*[\"'`]([^\"'`\n]{12,})[\"'`]", c):
                    if not RELLENO.search(m.group(2)):
                        anotar("secreto-en-codigo", rel, c.count("\n", 0, m.start()) + 1, "%s = …" % m.group(1))
                for m in re.finditer(r"(?<![\w.])fetch\(", c):
                    if "signal" not in c[m.start():m.start() + 600].split(";")[0]:
                        anotar("http-sin-plazo", rel, c.count("\n", 0, m.start()) + 1, "fetch sin signal")
    manifiestos = dependencias(raiz, anotar)
    if not total:
        sys.exit("No hay archivos Python ni JavaScript que revisar.")
    H.sort(key=lambda h: (h["prueba"], SEV[h["severidad"]], h["regla"], h["archivo"], h["linea"]))
    c = Counter(h["severidad"] for h in H if not h["prueba"])
    datos = {"proyecto": os.path.basename(raiz), "archivos": total, "severidad": {k: c[k] for k in SEV},
             "manifiestos": manifiestos, "no_analizados": ilegibles, "hallazgos": H}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
    out = ["# Línea base de backend", "", "- **Proyecto:** `%s`" % datos["proyecto"], "- **Archivos revisados:** %d" % total,
           "- **Hallazgos fuera de pruebas:** %d altos, %d medios, %d bajos" % (c["alta"], c["media"], c["baja"])]
    if ilegibles:
        out.append("- **No analizados por errores de sintaxis:** " + ", ".join("`%s`" % x for x in ilegibles[:10]))
    out.append("")
    for r in dict.fromkeys(h["regla"] for h in H if not h["prueba"]):
        hs = [h for h in H if h["regla"] == r and not h["prueba"]]
        out += ["## `%s` · %s (%d)" % (r, REGLAS[r][0], len(hs)), "", REGLAS[r][1] + ".", ""]
        out += ["- `%s:%d` · `%s`" % (h["archivo"], h["linea"], h["muestra"].replace("`", "'")) for h in hs[:15]]
        out += ["- … y %d más en el JSON" % (len(hs) - 15)] if len(hs) > 15 else []
        out.append("")
    en_pruebas = sum(h["prueba"] for h in H)
    if en_pruebas:
        out.append("En archivos de prueba: %d hallazgos, solo en el JSON." % en_pruebas)
    md = "\n".join(out)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(md)
        print("%d archivos · %d altos, %d medios, %d bajos → %s" % (total, c["alta"], c["media"], c["baja"], a.md))
    else:
        print(md)


if __name__ == "__main__":
    main()
