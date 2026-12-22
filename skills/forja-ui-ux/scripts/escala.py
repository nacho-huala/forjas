#!/usr/bin/env python3
"""Genera la escala tipográfica como tokens, con tamaño, interlineado y tracking juntos.

Uso: escala.py [--base 16] [--razon 1.2] [--subir 5] [--bajar 2] [--display 48,64] [--movil 360] [--escritorio 1280] [--formato tailwind|css] [--estricta]
  --razon      1.125 datos densos, 1.2 aplicaciones, 1.25 producto y marketing, 1.333 contenido, 1.414 editorial
  --display    tamaños grandes, en px de escritorio, fuera de la escala y fluidos. Solo para portadas
  --formato    tailwind escribe un bloque @theme para Tailwind v4 (por defecto)
  --estricta   borra además los tamaños de Tailwind que no estén aquí. Revisa antes los componentes de terceros:
               una clase como text-5xl deja de existir en silencio

Los tamaños salen en rem para respetar el tamaño de letra que eligió cada persona.
"""
import argparse
import sys

BAJO, ALTO = ["sm", "xs", "2xs"], ["lg", "xl", "2xl", "3xl", "4xl", "5xl", "6xl"]


def interlineado(px, cuerpo):
    if px == cuerpo:
        return 1.5
    for tope, v in ((13, 1.45), (18, 1.5), (21, 1.4), (26, 1.3), (34, 1.2), (47, 1.15)):
        if px <= tope:
            return v
    return 1.05


def tracking(px):
    return 0 if px < 24 else -0.01 if px < 40 else -0.02


def rem(px):
    return ("%.4f" % (px / 16)).rstrip("0").rstrip(".") + "rem"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--base", type=float, default=16)
    a.add_argument("--razon", type=float, default=1.2)
    a.add_argument("--subir", type=int, default=5)
    a.add_argument("--bajar", type=int, default=2)
    a.add_argument("--display", default="")
    a.add_argument("--movil", type=int, default=360)
    a.add_argument("--escritorio", type=int, default=1280)
    a.add_argument("--formato", choices=["tailwind", "css"], default="tailwind")
    a.add_argument("--estricta", action="store_true")
    o = a.parse_args()
    if not 1.05 <= o.razon <= 1.7:
        sys.exit("La razón debe estar entre 1.05 y 1.7")
    if not (1 <= o.subir <= len(ALTO) and 0 <= o.bajar <= len(BAJO)):
        sys.exit("--subir va de 1 a %d y --bajar de 0 a %d" % (len(ALTO), len(BAJO)))
    pasos, avisos = [], []
    for i in range(o.bajar, 0, -1):
        px = round(o.base / o.razon ** i)
        if px < 12:
            avisos.append("%s daba %d px; lo dejé en 12, el mínimo para texto que informa" % (BAJO[i - 1], px))
            px = 12
        pasos.append((BAJO[i - 1], px))
    pasos.append(("base", o.base))
    pasos += [(ALTO[i - 1], round(o.base * o.razon ** i)) for i in range(1, o.subir + 1)]
    unicos = pasos
    for (n1, p1), (n2, p2) in zip(unicos, unicos[1:]):
        if p2 - p1 < 2:
            avisos.append("%s y %s %s: distínguelos con peso o color, no con tamaño" % (n1, n2, "miden lo mismo" if p1 == p2 else "difieren en %g px" % (p2 - p1)))
    tw = o.formato == "tailwind"
    out = ["@theme {"] + (["  --text-*: initial;"] if o.estricta else []) if tw else [":root {"]

    def emitir(nom, tam, lh, tr, nota=""):
        sep = "--" if tw else "-"
        out.append("  --text-%s: %s;%s" % (nom, tam, "  /* %s */" % nota if nota else ""))
        out.append("  --text-%s%sline-height: %g;" % (nom, sep, lh))
        if tr:
            out.append("  --text-%s%sletter-spacing: %gem;" % (nom, sep, tr))

    for n, px in unicos:
        emitir(n, rem(px), interlineado(px, o.base), tracking(px), "%g px" % px)
    ds = [float(x) for x in o.display.split(",") if x.strip()]
    for i, mx in enumerate(sorted(ds), 1):
        mn = max(round(mx * .62), unicos[-1][1])
        if mx <= mn:
            sys.exit("El display de %g px no supera al mayor de la escala (%g px)" % (mx, unicos[-1][1]))
        pend = (mx - mn) / (o.escritorio - o.movil)
        b = mn - pend * o.movil
        # b en rem mantiene la respuesta al zoom y al tamaño de letra del usuario.
        emitir("display-%d" % i, "clamp(%s, %s + %.3fvw, %s)" % (rem(mn), rem(b), pend * 100, rem(mx)), 1.05, -0.02, "%g a %g px" % (mn, mx))
        if mx > 2.5 * mn:
            avisos.append("display-%d crece más de 2,5 veces: con zoom al 200 %% puede no duplicarse (WCAG 1.4.4)" % i)
    print("\n".join(out) + "\n}")
    for x in avisos:
        print("/* Aviso: %s */" % x)


if __name__ == "__main__":
    main()
