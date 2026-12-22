#!/usr/bin/env python3
"""Prueba de caja negra de defensas HTTP comunes sobre TU API en desarrollo. Solo biblioteca estándar.

Uso: probar_api.py http://localhost:8000 [--post /ruta] [--json '{"a":1}'] [--limitada /ruta] [--lenta /ruta] [--autorizado]
  --post      ruta POST que modifica estado (prueba CSRF, tamaño y JSON roto)
  --limitada  ruta con límite de solicitudes; se llama hasta recibir 429
  --lenta     ruta que supera el plazo, para comprobar que se corta
Envía pocas solicitudes. Fuera de localhost exige --autorizado: úsalo solo con sistemas propios
y nunca contra producción. Un "ok" no certifica que la API sea segura.
"""
import argparse
import http.client
import ipaddress
import json
import re
import sys
import time
from urllib.parse import urlsplit

RES = {"ok": 0, "FALLA": 0, "aviso": 0}
FUGA = re.compile(r"Traceback|at .+\.(?:js|ts|mjs):\d+|File \"|node_modules|site-packages|SQLSTATE|psycopg|django\.", re.I)


def anotar(estado, texto):
    RES[estado] += 1
    print("  %-6s %s" % (estado, texto))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base")
    p.add_argument("--post")
    p.add_argument("--json", default="{}")
    p.add_argument("--limitada")
    p.add_argument("--metodo-limitada", default="POST")
    p.add_argument("--lenta")
    p.add_argument("--max-limite", type=int, default=30)
    p.add_argument("--autorizado", action="store_true")
    a = p.parse_args()
    u = urlsplit(a.base)
    if u.scheme not in ("http", "https") or not u.hostname:
        sys.exit("URL no válida")
    try:
        local = ipaddress.ip_address(u.hostname).is_loopback
    except ValueError:
        local = u.hostname == "localhost" or u.hostname.endswith((".localhost", ".test"))
    if not local and not a.autorizado:
        sys.exit("No es un host local. Agrega --autorizado solo si el sistema es tuyo y no es producción.")

    def pedir(metodo, ruta, cuerpo=None, cab=None, espera=40):
        clase = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
        c = clase(u.hostname, u.port, timeout=espera)
        try:
            c.request(metodo, u.path.rstrip("/") + ruta, body=cuerpo, headers=cab or {}, encode_chunked=False)
            r = c.getresponse()
            return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read(200_000).decode("utf-8", "replace"), r.headers.get_all("set-cookie") or []
        except (ConnectionResetError, BrokenPipeError, http.client.RemoteDisconnected):
            return 0, {}, "", []
        finally:
            c.close()

    try:
        est, cab, cuerpo, galletas = pedir("GET", "/no-existe-%d" % time.time())
    except OSError as e:
        sys.exit("No responde: %s" % e)

    print("Cabeceras y errores")
    anotar("ok" if est == 404 else "aviso", "ruta inexistente responde %d" % est)
    anotar("FALLA" if FUGA.search(cuerpo) else "ok", "el 404 no revela detalles internos")
    anotar("ok" if cab.get("x-content-type-options") == "nosniff" else "FALLA", "X-Content-Type-Options: nosniff")
    anotar("FALLA" if "x-powered-by" in cab else "ok", "sin X-Powered-By")
    if re.search(r"\d+\.\d+", cab.get("server", "")):
        anotar("aviso", "Server revela versión: %s" % cab["server"])
    anotar("ok" if cab.get("x-request-id") else "aviso", "identificador de solicitud en la respuesta")
    if u.scheme == "https":
        anotar("ok" if "strict-transport-security" in cab else "FALLA", "HSTS")

    print("CORS")
    _, cab, _, _ = pedir("GET", "/", cab={"Origin": "https://atacante.example"})
    ao = cab.get("access-control-allow-origin")
    if ao == "https://atacante.example":
        anotar("FALLA", "refleja cualquier origen%s" % (" y admite credenciales" if cab.get("access-control-allow-credentials") == "true" else ""))
    else:
        anotar("aviso" if ao == "*" else "ok", "Access-Control-Allow-Origin: %s" % (ao or "ausente"))

    print("Rutas que suelen quedar expuestas")
    for r in ("/docs", "/openapi.json", "/api-docs", "/swagger", "/.env", "/metrics", "/admin/login/", "/__debug__/", "/graphql"):
        est, _, _, _ = pedir("GET", r)
        if est in (200, 301, 302, 307):
            anotar("FALLA" if r == "/.env" and est == 200 else "aviso", "%s responde %d: confirma que deba ser público" % (r, est))

    if a.post:
        print("POST %s" % a.post)
        js = {"Content-Type": "application/json"}
        est, _, _, galletas = pedir("POST", a.post, a.json, js)
        anotar("ok" if 200 <= est < 300 else "aviso", "solicitud normal responde %d" % est)
        est, _, _, _ = pedir("POST", a.post, a.json, {**js, "Origin": "https://atacante.example", "Sec-Fetch-Site": "cross-site"})
        anotar("ok" if est in (401, 403) else "FALLA", "solicitud desde otro sitio responde %d" % est)
        est, _, cuerpo, _ = pedir("POST", a.post, "{mal", js)
        anotar("ok" if 400 <= est < 500 and not FUGA.search(cuerpo) else "FALLA", "JSON mal formado responde %d sin detalles internos" % est)
        est, _, cuerpo, _ = pedir("POST", a.post, "[" * 50_000 + "]" * 50_000, js)
        anotar("ok" if 400 <= est < 500 else "FALLA", "JSON muy anidado responde %d" % est)
        est, _, _, _ = pedir("POST", a.post, '{"x":"%s"}' % ("a" * 12_000_000), js)
        anotar("ok" if est in (0, 413) else "FALLA", "cuerpo de 12 MB: %s" % (est or "conexión cortada"))
        for g in galletas:
            nombre, attrs = g.split("=", 1)[0], g.lower()
            for x in ("httponly", "secure", "samesite"):
                if x not in attrs:
                    anotar("aviso", "cookie %s sin %s" % (nombre, x))

    if a.lenta:
        print("Plazo")
        t = time.monotonic()
        try:
            est, _, _, _ = pedir("GET", a.lenta, espera=45)
            anotar("ok" if est in (408, 503, 504) else "FALLA", "%s responde %d en %.1f s" % (a.lenta, est, time.monotonic() - t))
        except TimeoutError:
            anotar("FALLA", "%s sigue abierta tras 45 s" % a.lenta)

    if a.limitada:
        print("Límite de solicitudes")
        m = a.metodo_limitada.upper()
        args = (a.json, {"Content-Type": "application/json"}) if m != "GET" else (None, None)
        for i in range(1, a.max_limite + 1):
            est, cab, _, _ = pedir(m, a.limitada, *args)
            if est == 429:
                anotar("ok", "429 en la solicitud %d" % i)
                anotar("ok" if cab.get("retry-after", "").isdigit() else "aviso", "Retry-After: %s" % cab.get("retry-after"))
                est, _, _, _ = pedir(m, a.limitada, args[0], {**(args[1] or {}), "X-Forwarded-For": "203.0.113.77"})
                anotar("ok" if est == 429 else "FALLA", "cambiar X-Forwarded-For no evita el límite (%d)" % est)
                break
        else:
            anotar("FALLA", "sin 429 tras %d solicitudes" % a.max_limite)

    print("\n%d ok, %d fallas, %d avisos" % (RES["ok"], RES["FALLA"], RES["aviso"]))
    sys.exit(1 if RES["FALLA"] else 0)


if __name__ == "__main__":
    main()
