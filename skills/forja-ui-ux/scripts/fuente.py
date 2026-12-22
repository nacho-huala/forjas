#!/usr/bin/env python3
"""Revisa un archivo de fuente antes de elegirlo: cobertura, funciones, ejes, licencia, peso y respaldo sin salto.

Uso: fuente.py ARCHIVO.woff2 [...] [--idiomas es,en,pt] [--css "Nombre"]
  --idiomas   idiomas que debe cubrir (es, en, pt, fr, de, it, ca, pl, vi, tr). Por defecto es,en
  --css       imprime el @font-face del respaldo con métricas ajustadas, para proyectos sin next/font

Requiere: pip install fonttools brotli
"""
import argparse
import os
import sys

try:
    from fontTools.ttLib import TTFont
except ImportError:
    sys.exit("Falta fontTools: pip install fonttools brotli")

LETRAS = {
    "es": "áéíóúüñÁÉÍÓÚÜÑ¿¡ºª«»", "en": "", "pt": "áâãàçéêíóôõúÁÂÃÀÇÉÊÍÓÔÕÚ", "fr": "àâæçéèêëîïôœùûüÿÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ«»",
    "de": "äöüßÄÖÜẞ„", "it": "àèéìíòóùúÀÈÉÌÒÙ", "ca": "àçèéíïòóúüÀÇÈÉÍÏÒÓÚÜ·", "pl": "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
    "vi": "ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ", "tr": "çğıöşüÇĞİÖŞÜ",
}
COMUNES = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,;:!?()[]{}/\\@#%&*+-=<>\"'“”‘’–—…•·°©®™×÷−€$£"
FUNCIONES = {"tnum": "cifras tabulares", "lnum": "cifras alineadas", "onum": "cifras de texto", "zero": "cero distinguible", "frac": "fracciones",
             "smcp": "versalitas reales", "case": "signos para mayúsculas", "ss01": "alternativas de estilo", "kern": "kerning"}
# Ancho medio de las letras en los respaldos de sistema. Mismo método y cifras que next/font.
RESPALDOS = {"sans": ("Arial", 934.5116279069767 / 2048), "serif": ("Times New Roman", 854.3953488372093 / 2048)}
MUESTRA = "aaabcdeeeefghiijklmnnoopqrrssttuvwxyz      "


def nombre(f, i):
    r = f["name"].getDebugName(i)
    return (r or "").strip()


def revisar(ruta, idiomas, css):
    f = TTFont(ruta, lazy=True)
    mapa, upm, hhea, os2 = f.getBestCmap(), f["head"].unitsPerEm, f["hhea"], f["OS/2"]
    anchos = f["hmtx"].metrics
    kb = os.path.getsize(ruta) / 1024
    print("## %s" % (nombre(f, 16) or nombre(f, 1) or os.path.basename(ruta)))
    print("- Archivo: %s, %.0f KB%s" % (os.path.basename(ruta), kb, "" if ruta.endswith(".woff2") else ". Conviértelo a WOFF2 para la web"))
    if "fvar" in f:
        print("- Variable: " + ", ".join("%s %g a %g" % (a.axisTag, a.minValue, a.maxValue) for a in f["fvar"].axes))
    else:
        print("- Estática, peso %d%s" % (os2.usWeightClass, ", cursiva" if f["head"].macStyle & 2 or os2.fsSelection & 1 else ""))

    falta = [c for c in COMUNES if ord(c) not in mapa]
    if falta:
        print("- Faltan signos comunes: " + " ".join(falta))
    for i in idiomas:
        n = [c for c in LETRAS[i] if ord(c) not in mapa]
        print("- Idioma %s: %s" % (i, "completo" if not n else "FALTAN " + " ".join(n) + ". Si es un subconjunto (latin-ext), revisa el otro archivo"))

    tiene = set()
    for t in ("GSUB", "GPOS"):
        if t in f and f[t].table.FeatureList:
            tiene |= {r.FeatureTag for r in f[t].table.FeatureList.FeatureRecord}
    if "kern" in f:
        tiene.add("kern")
    cifras = {anchos[mapa[ord(d)]][0] for d in "0123456789" if ord(d) in mapa}
    print("- Tiene: " + (", ".join(v for k, v in FUNCIONES.items() if k in tiene) or "ninguna función opcional"))
    if len(cifras) == 1:
        print("- Cifras: ya son de ancho uniforme por defecto; sirven en tablas")
    elif "tnum" in tiene:
        print("- Cifras: proporcionales por defecto; en tablas activa `tabular-nums`")
    else:
        print("- Cifras: proporcionales y sin tabulares. NO sirve para tablas ni números que cambian: usa otra para datos")

    x, cap = getattr(os2, "sxHeight", 0) or 0, getattr(os2, "sCapHeight", 0) or 0
    if x:
        r = x / upm
        print("- Altura de x: %.2f em (%s)%s" % (r, "alta: se ve grande, pide más interlineado" if r >= .52 and r < .65 else "no aplica" if r >= .65 else "media" if r >= .46 else "baja: se ve pequeña, sube el tamaño",
                                               "; mayúscula %.2f em" % (cap / upm) if cap else ""))
    if x and cap and x > cap * .97:
        print("- Solo tiene mayúsculas (o las minúsculas se dibujan igual): úsala en titulares, nunca en texto corrido")
    alto = (hhea.ascent - hhea.descent + hhea.lineGap) / upm
    if alto > 1.35 or alto < 1.0:
        print("- Caja vertical propia de %.2f em: puede verse descentrada en botones. Compruébalo o usa `text-box`" % alto)

    lic, url = nombre(f, 13), nombre(f, 14)
    libre = any(k in (lic + url).lower() for k in ("open font", "openfontlicense", "sil.org/ofl", "apache"))
    print("- Licencia declarada: %s %s" % (" ".join(lic.split())[:160] or ("abierta" if libre else "ninguna"), url))
    fs = os2.fsType & 0xF
    if fs == 2:
        print("- AVISO: el archivo se declara con incrustación restringida. Confirma la licencia web antes de usarla")
    if not libre:
        print("- Confirma la licencia web con quien la vende: esto es solo lo que dice el archivo")

    faltan = [c for c in set(MUESTRA) if ord(c) not in mapa]
    if not faltan:
        medio = sum(anchos[mapa[ord(c)]][0] for c in MUESTRA) / len(MUESTRA) / upm
        serif = os2.panose.bFamilyType == 2 and 2 <= os2.panose.bSerifStyle <= 10
        base, ancho = RESPALDOS["serif" if serif else "sans"]
        aj = medio / ancho
        v = dict(a=hhea.ascent / upm / aj, d=abs(hhea.descent) / upm / aj, g=hhea.lineGap / upm / aj)
        print("- Respaldo: %s al %.1f %%%s" % (base, aj * 100, ". Se parece poco: el cambio se notará" if abs(aj - 1) > .15 else ""))
        if css:
            print('\n```css\n@font-face {\n  font-family: "%s Respaldo";\n  src: local("%s");\n  size-adjust: %.2f%%;\n  ascent-override: %.2f%%;\n  descent-override: %.2f%%;\n  line-gap-override: %.2f%%;\n}\n'
                  '/* font-family: "%s", "%s Respaldo", %s; */\n```' % (css, base, aj * 100, v["a"] * 100, v["d"] * 100, v["g"] * 100, css, css, "serif" if serif else "sans-serif"))
    print()


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("archivos", nargs="+")
    a.add_argument("--idiomas", default="es,en")
    a.add_argument("--css", metavar="NOMBRE")
    o = a.parse_args()
    ids = [i.strip() for i in o.idiomas.split(",") if i.strip()]
    malos = [i for i in ids if i not in LETRAS]
    if malos:
        sys.exit("Idiomas sin tabla: %s. Existen: %s" % (", ".join(malos), ", ".join(LETRAS)))
    for r in o.archivos:
        try:
            revisar(r, ids, o.css)
        except Exception as e:  # noqa: BLE001 - un archivo dañado no impide revisar los demás
            print("## %s\n- No se pudo leer: %s\n" % (os.path.basename(r), e))


if __name__ == "__main__":
    main()
