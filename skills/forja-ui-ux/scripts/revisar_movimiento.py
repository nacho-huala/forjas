#!/usr/bin/env python3
"""Abre una página y mide su movimiento real: qué se anima, cuánto dura, qué cuesta y qué queda con movimiento reducido.

Uso: revisar_movimiento.py URL_O_ARCHIVO [--clic SELECTOR ...] [--fotos CARPETA] [--ancho 1280] [--detalle]
  --clic    pulsa esos elementos, en orden, para medir también lo que ocurre al interactuar
  --detalle lista cada animación encontrada
  --fotos   guarda capturas al inicio, a mitad y al final del recorrido, en modo normal y reducido

Requiere: pip install playwright && playwright install chromium
Ve lo que usa el motor del navegador (CSS y Web Animations). GSAP y los lienzos mueven estilos a mano:
por eso además vigila qué elementos cambian de estilo cuadro a cuadro.
"""
import argparse
import os
import sys

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("Falta Playwright: pip install playwright && playwright install chromium")

COSTOSAS = {"width", "height", "top", "left", "right", "bottom", "margin", "padding", "inset", "font-size", "line-height", "border-width",
            "grid-template-rows", "grid-template-columns", "gap", "max-height", "max-width", "min-height", "flex-basis"}
PINTAN = {"box-shadow", "filter", "backdrop-filter", "clip-path", "background-position", "border-radius"}
MUEVEN = {"transform", "translate", "scale", "rotate", "offset-distance", "stroke-dashoffset"} | COSTOSAS

VIGIA = """() => {
  window.__mov = {anim: {}, estilo: {}, salto: 0};
  const nom = e => !e ? '?' : e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\\s+/).slice(0, 2).join('.') : '');
  const k = p => p.replace(/[A-Z]/g, c => '-' + c.toLowerCase());
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) window.__mov.salto += e.value; })).observe({type: 'layout-shift', buffered: true});
  const mira = () => {
    document.getAnimations().forEach(a => {
      const f = a.effect; if (!f || !f.getKeyframes) return;
      const t = f.getComputedTiming(), props = new Set();
      const cuadros = f.getKeyframes();
      cuadros.forEach(c => Object.keys(c).forEach(p => { if (!['offset', 'computedOffset', 'easing', 'composite'].includes(p)) props.add(k(p)); }));
      const cambia = [...props].filter(p => new Set(cuadros.map(c => { const q = Object.keys(c).find(x => k(x) === p); return q ? c[q] : undefined; })).size > 1);
      if (a.transitionProperty && !cambia.includes(a.transitionProperty)) cambia.push(a.transitionProperty);
      const id = nom(f.target) + (f.pseudoElement || '') + '|' + cambia.sort().join(',');
      window.__mov.anim[id] = {quien: nom(f.target) + (f.pseudoElement || ''), props: cambia, ms: typeof t.duration === 'number' ? t.duration : 0,
        infinita: t.iterations === Infinity, scroll: !(a.timeline instanceof DocumentTimeline), retraso: t.delay || 0};
    });
    requestAnimationFrame(mira);
  };
  requestAnimationFrame(mira);
  new MutationObserver(ms => ms.forEach(m => { const q = nom(m.target); window.__mov.estilo[q] = (window.__mov.estilo[q] || 0) + 1; }))
    .observe(document, {subtree: true, attributes: true, attributeFilter: ['style', 'transform']});
}"""


def medir(nav, url, reducido, o):
    c = nav.new_context(viewport={"width": o.ancho, "height": 800}, reduced_motion="reduce" if reducido else "no-preference")
    p = c.new_page()
    errores = []
    p.on("pageerror", lambda e: errores.append(str(e)))
    p.add_init_script("(%s)()" % VIGIA)
    p.goto(url)
    p.wait_for_timeout(1200)
    alto = p.evaluate("document.documentElement.scrollHeight - innerHeight")

    def foto(n):
        if o.fotos:
            os.makedirs(o.fotos, exist_ok=True)
            p.screenshot(path=os.path.join(o.fotos, "%s-%s.png" % ("reducido" if reducido else "normal", n)))
    foto("inicio")
    # Rueda en pasos cortos, como una persona: los saltos grandes falsean la medición de elementos fijados.
    p.mouse.move(o.ancho / 2, 400)
    pasos = min(120, max(1, int(alto / 60)))
    for i in range(1, pasos + 1):
        p.mouse.wheel(0, max(60, alto / pasos))
        p.wait_for_timeout(35)
        if i == pasos // 2:
            foto("mitad")
    p.wait_for_timeout(400)
    foto("final")
    if o.clic:
        p.evaluate("scrollTo({top: 0, behavior: 'instant'})")
    for s in o.clic:
        try:
            p.click(s, timeout=3000)
        except Exception:  # noqa: BLE001 - se informa y se sigue con los demás
            print("  No pude pulsar %s" % s)
        p.wait_for_timeout(700)
    r = p.evaluate("window.__mov")
    r["errores"] = errores
    c.close()
    return r


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("url")
    a.add_argument("--clic", action="append", default=[])
    a.add_argument("--fotos")
    a.add_argument("--detalle", action="store_true")
    a.add_argument("--ancho", type=int, default=1280)
    o = a.parse_args()
    url = o.url if "://" in o.url else "file://" + os.path.abspath(o.url)
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        n, r = medir(nav, url, False, o), medir(nav, url, True, o)
        nav.close()
    an, alto, medio = list(n["anim"].values()), [], []
    for x in an:
        q, ps = x["quien"], set(x["props"])
        if ps & COSTOSAS:
            medio.append("%s anima %s: recalcula la página en cada cuadro" % (q, ", ".join(sorted(ps & COSTOSAS))))
        if ps & PINTAN and (x["infinita"] or x["ms"] > 400 or x["scroll"]):
            medio.append("%s anima %s de forma sostenida: repinta en cada cuadro" % (q, ", ".join(sorted(ps & PINTAN))))
        if x["infinita"]:
            medio.append("%s se repite sin fin: si no es un indicador de carga, necesita un control de pausa (WCAG 2.2.2)" % q)
        elif x["ms"] > 600 and not x["scroll"]:
            medio.append("%s dura %d ms: se siente lento si responde a una acción" % (q, x["ms"]))
    for x in r["anim"].values():
        ps = set(x["props"]) & MUEVEN
        if ps and x["scroll"]:
            medio.append("%s se mueve con el scroll aun con movimiento reducido: aceptable si es pequeño, como una barra de avance" % x["quien"])
        elif ps - {"grid-template-rows", "height"} and x["ms"] > 1:
            alto.append("%s sigue moviéndose con movimiento reducido (%s)" % (x["quien"], ", ".join(sorted(ps))))
    guion = {k: v for k, v in n["estilo"].items() if v > 25}
    sigue = {k: v for k, v in r["estilo"].items() if v > 25}
    for k, v in sigue.items():
        alto.append("%s cambia de estilo por JavaScript %d veces aun con movimiento reducido" % (k, v))
    if n["salto"] > .1:
        alto.append("Salto de contenido (CLS) de %.2f: el máximo recomendado es 0,10" % n["salto"])
    for e in set(n["errores"] + r["errores"]):
        alto.append("Error de JavaScript: " + e[:160])
    if o.detalle:
        for x in an:
            print("%s: %s, %s%s" % (x["quien"], ", ".join(x["props"]) or "sin cambios", "con el scroll" if x["scroll"] else "%d ms" % x["ms"], ", sin fin" if x["infinita"] else ""))
        print()
    print("%d animaciones en modo normal, %d en reducido. Movidos por JavaScript: %d. CLS %.3f" % (len(an), len(r["anim"]), len(guion), n["salto"]))
    for tit, l in (("Altos", alto), ("Medios", medio)):
        if l:
            print("\n%s:" % tit + "".join("\n- " + x for x in dict.fromkeys(l)))
    if not alto and not medio:
        print("Sin hallazgos. Mira igual las capturas: esto no juzga si el movimiento ayuda.")
    sys.exit(1 if alto else 0)


if __name__ == "__main__":
    main()
