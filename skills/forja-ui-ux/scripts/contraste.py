#!/usr/bin/env python3
"""Comprueba el contraste WCAG de los tokens de color en claro y oscuro.

Uso: contraste.py tokens.css [otro.css ...] [--par TEXTO:FONDO[:MINIMO] ...]
Encuentra solo los pares X-foreground / X (o on-X / X), además de foreground con
background, surface, card y muted. El texto exige 4.5; --par admite otro mínimo
(3 para texto grande, iconos, bordes de controles y series de gráficos).
Sale con código 1 si algún par falla. Lo que no puede resolver lo lista como
"sin evaluar": no cuenta como aprobado.
"""
import argparse
import math
import re
import sys

NOMBRES = {"white": (1, 1, 1), "black": (0, 0, 0)}


def bloques(css):
    """Devuelve (selectores anidados, declaraciones) de cada bloque."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    pila, buf, res = [], "", []
    for ch in css:
        if ch == "{":
            corte = max(buf.rfind(";"), -1)
            if pila and corte >= 0:
                res.append((list(pila), buf[:corte + 1]))
            pila.append(buf[corte + 1:].strip())
            buf = ""
        elif ch == "}":
            if pila:
                res.append((list(pila), buf))
                pila.pop()
            buf = ""
        else:
            buf += ch
    return res


def tema_de(pila):
    """claro, oscuro, o None si el bloque no define tokens globales."""
    s = " ".join(pila)
    if re.search(r"prefers-contrast|forced-colors|@media\s+print", s):
        return None
    sel = pila[-1]
    if not re.search(r":root|html|body|:host|@theme|\.dark|\.light|data-(?:theme|mode)|color-scheme", sel):
        return None
    if re.search(r"prefers-color-scheme:\s*dark", s):
        return "claro" if re.search(r"light", sel) and "not" not in sel else "oscuro"
    if re.search(r"\.dark(?![\w-])|data-(?:theme|mode)=[\"']?dark", re.sub(r":not\([^)]*\)", "", sel)):
        return "oscuro"
    return "claro"


def leer(rutas):
    claro, oscuro = {}, {}
    for r in rutas:
        with open(r, encoding="utf-8") as f:
            for pila, cuerpo in bloques(f.read()):
                t = tema_de(pila)
                if t is None:
                    continue
                for n, v in re.findall(r"--([\w-]+)\s*:\s*([^;]+)(?:;|$)", cuerpo):
                    # @theme inline puede declarar --x: var(--x); no aporta valor.
                    if re.fullmatch(r"var\(\s*--%s\s*\)" % re.escape(n), v.strip()):
                        continue
                    (oscuro if t == "oscuro" else claro)[n] = v.strip()
    return claro, {**claro, **oscuro}, bool(oscuro)


def partir(s):
    """Separa por comas del primer nivel."""
    res, nivel, act = [], 0, ""
    for ch in s:
        nivel += (ch == "(") - (ch == ")")
        if ch == "," and nivel == 0:
            res.append(act.strip())
            act = ""
        else:
            act += ch
    return res + [act.strip()]


def resolver(v, toks, oscuro, prof=0):
    if prof > 20:
        raise ValueError("referencia circular")
    while "var(" in v:
        i = v.index("var(")
        nivel, j = 0, i + 3
        for j in range(i + 3, len(v)):
            nivel += (v[j] == "(") - (v[j] == ")")
            if nivel == 0:
                break
        args = partir(v[i + 4:j])
        nombre = args[0].lstrip("-")
        if nombre in toks:
            val = resolver(toks[nombre], toks, oscuro, prof + 1)
        elif len(args) > 1:
            val = resolver(",".join(args[1:]), toks, oscuro, prof + 1)
        else:
            raise ValueError("no existe --%s" % nombre)
        v = v[:i] + val + v[j + 1:]
    m = re.fullmatch(r"light-dark\((.*)\)", v.strip(), re.S)
    if m:
        return resolver(partir(m.group(1))[1 if oscuro else 0], toks, oscuro, prof + 1)
    return v.strip()


def num(s, base=1.0):
    return float(s[:-1]) / 100 * base if s.endswith("%") else float(s)


def ang(s):
    for u, f in (("deg", 1), ("grad", 0.9), ("rad", 180 / math.pi), ("turn", 360)):
        if s.endswith(u):
            return float(s[:-len(u)]) * f
    return float(s)


def a_srgb(x):
    x = min(1, max(0, x))
    return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055


def color(v):
    v = v.strip().lower()
    if v in NOMBRES:
        return NOMBRES[v]
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m and len(m.group(1)) in (3, 4, 6, 8):
        h = m.group(1)
        if len(h) < 5:
            h = "".join(c * 2 for c in h)
        if len(h) == 8 and h[6:] != "ff":
            raise ValueError("tiene transparencia")
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # Formato antiguo de shadcn: "222 47% 11%"
    if re.fullmatch(r"[\d.]+(?:deg)?\s+[\d.]+%\s+[\d.]+%", v):
        v = "hsl(%s)" % v
    m = re.fullmatch(r"(rgba?|hsla?|oklch|oklab)\((.*)\)", v, re.S)
    if not m or re.search(r"[a-z-]+\(|\bfrom\b", m.group(2)):
        raise ValueError("formato no admitido: %s" % v[:50])
    f, p = m.group(1).rstrip("a") if m.group(1) in ("rgba", "hsla") else m.group(1), re.split(r"[\s,/]+", m.group(2).strip())
    p = ["0" if x == "none" else x for x in p]
    if len(p) not in (3, 4):
        raise ValueError("formato no admitido: %s" % v[:50])
    if len(p) == 4 and num(p[3]) < 1:
        raise ValueError("tiene transparencia")
    if f == "rgb":
        return tuple(min(1, max(0, num(x, 255) / 255)) for x in p[:3])
    if f == "hsl":
        h, s, l = ang(p[0]) % 360, num(p[1]), num(p[2])
        k = lambda n: (n + h / 30) % 12
        t = s * min(l, 1 - l)
        return tuple(l - t * max(-1, min(k(n) - 3, 9 - k(n), 1)) for n in (0, 8, 4))
    L = num(p[0])
    if f == "oklch":
        c, h = num(p[1], 0.4), math.radians(ang(p[2]))
        A, B = c * math.cos(h), c * math.sin(h)
    else:
        A, B = num(p[1], 0.4), num(p[2], 0.4)
    l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3
    m_ = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3
    s = (L - 0.0894841775 * A - 1.2914855480 * B) ** 3
    return (a_srgb(4.0767416621 * l - 3.3077115913 * m_ + 0.2309699292 * s),
            a_srgb(-1.2684380046 * l + 2.6097574011 * m_ - 0.3413193965 * s),
            a_srgb(-0.0041960863 * l - 0.7034186147 * m_ + 1.7076147010 * s))


def luminancia(c):
    r, g, b = (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    x, y = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def pares_auto(toks):
    res = []
    for n in toks:
        fondo = None
        if n.endswith("-foreground"):
            fondo = n[:-len("-foreground")]
        else:
            m = re.fullmatch(r"(color-)?on-(.+)", n)
            if m:
                fondo = (m.group(1) or "") + m.group(2)
        if fondo and fondo in toks:
            res.append((n, fondo, 4.5))
    for pre in ("", "color-"):
        for texto in ("foreground", "foreground-muted", "muted-foreground"):
            for fondo in ("background", "surface", "surface-muted", "card"):
                if pre + texto in toks and pre + fondo in toks:
                    res.append((pre + texto, pre + fondo, 4.5))
    # @theme inline de Tailwind repite cada token como --color-X: var(--X).
    alias = lambda n: n[6:] if n.startswith("color-") and re.fullmatch(
        r"var\(\s*--%s\s*\)" % re.escape(n[6:]), toks[n]) and n[6:] in toks else n
    return list(dict.fromkeys((alias(t), alias(f), m) for t, f, m in res))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("css", nargs="+")
    ap.add_argument("--par", action="append", default=[], metavar="TEXTO:FONDO[:MINIMO]")
    a = ap.parse_args()
    try:
        claro, oscuro, hay_oscuro = leer(a.css)
    except OSError as e:
        sys.exit("No se pudo leer: %s" % e)
    if any("light-dark(" in v for v in claro.values()):
        hay_oscuro = True
    pares = pares_auto(oscuro)
    for p in a.par:
        x = p.split(":")
        if len(x) not in (2, 3):
            sys.exit("Par no válido: %s" % p)
        try:
            pares.append((x[0].lstrip("-"), x[1].lstrip("-"), float(x[2]) if len(x) == 3 else 4.5))
        except ValueError:
            sys.exit("Mínimo no válido: %s" % p)
    if not pares:
        sys.exit("No encontré pares de color. Indícalos con --par TEXTO:FONDO[:MINIMO].")
    fallos = pendientes = 0
    for tema, toks, es_osc in (("claro", claro, False), ("oscuro", oscuro, True)):
        if es_osc and not hay_oscuro:
            print("\nTema oscuro: no detectado.")
            continue
        print("\nTema %s" % tema)
        for t, f, minimo in pares:
            etiqueta = "--%s sobre --%s" % (t, f)
            try:
                cols = []
                for n in (t, f):
                    if n not in toks:
                        raise ValueError("no existe --%s" % n)
                    cols.append(color(resolver(toks[n], toks, es_osc)))
                r = ratio(*cols)
            except ValueError as e:
                pendientes += 1
                print("  ?      %s: sin evaluar (%s)" % (etiqueta, e))
                continue
            ok = r >= minimo
            fallos += not ok
            print("  %s %5.2f  %s (mínimo %g)" % ("ok   " if ok else "FALLA", r, etiqueta, minimo))
    print("\n%d fallos, %d sin evaluar" % (fallos, pendientes))
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
