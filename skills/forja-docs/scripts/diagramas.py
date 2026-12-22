"""Diagramas SVG sin dependencias: tablas con sus relaciones, diagramas de flujo y de secuencia (subconjunto de Mermaid).

Los colores salen de las variables del sitio (--tinta, --tenue, --linea, --superficie, --acento, --fondo).
"""
import re
from collections import defaultdict
from html import escape
from itertools import permutations

ALTO_FILA, ALTO_CAB = 24, 34


def ancho_texto(t, px=13):
    estrechas = sum(c in "iljtfrI.,:;'|()[] " for c in t)
    anchas = sum(c in "mwMWÑGOQ@%" or c.isupper() for c in t)
    return (len(t) * 0.62 - estrechas * 0.25 + anchas * 0.15) * px  # holgado: la fuente la pone cada proyecto


def recortar(t, maximo, px=13):
    if ancho_texto(t, px) <= maximo:
        return t
    while t and ancho_texto(t + "…", px) > maximo:
        t = t[:-1]
    return t.rstrip() + "…"


def red(v):
    return int(v + 0.5)  # round() lleva .5 al par y tuerce líneas rectas


class Nodo:
    def __init__(self, id, w, h, datos=None):
        self.id, self.w, self.h, self.datos = id, w, h, datos
        self.x = self.y = 0
        self.capa = 0


class Arista:
    """a queda a la izquierda si se puede. pa y pb: altura del punto de conexión dentro de cada nodo."""

    def __init__(self, a, b, pa=None, pb=None, **datos):
        self.a, self.b, self.pa, self.pb, self.datos, self.puntos = a, b, pa, pb, datos, []


def _capas(ids, pares):
    """Capa por camino más largo; invierte lo que cierre un ciclo."""
    sal = defaultdict(list)
    for a, b in pares:
        if a != b and b not in sal[a]:
            sal[a].append(b)
    estado, atras = {}, set()

    def visitar(n):
        pila = [(n, iter(sal[n]))]
        estado[n] = 1
        while pila:
            u, it = pila[-1]
            v = next(it, None)
            if v is None:
                estado[u] = 2
                pila.pop()
            elif estado.get(v) == 1:
                atras.add((u, v))
            elif v not in estado:
                estado[v] = 1
                pila.append((v, iter(sal[v])))

    entra = {b for a in sal for b in sal[a]}
    for n in [*(i for i in ids if i not in entra), *ids]:
        if n not in estado:
            visitar(n)
    dirs = [(v, u) if (u, v) in atras else (u, v) for u in sal for v in sal[u]]
    capa = {n: 0 for n in ids}
    for _ in ids:
        cambio = False
        for u, v in dirs:
            if capa[v] < capa[u] + 1:
                capa[v], cambio = capa[u] + 1, True
        if not cambio:
            break
    # Acerca los orígenes a sus destinos: acorta líneas.
    for n in ids:
        hijos = [capa[v] for u, v in dirs if u == n]
        if hijos and not any(v == n for _, v in dirs):
            capa[n] = min(hijos) - 1
    base = min(capa.values(), default=0)
    return {n: c - base for n, c in capa.items()}


def distribuir(nodos, aristas, sep_y=28, calle=56, margen=16, ancho_rotulo=0):
    """Ubica nodos y traza aristas ortogonales. Devuelve (ancho, alto)."""
    por_id = {n.id: n for n in nodos}
    propias = [e for e in aristas if e.a == e.b]
    otras = [e for e in aristas if e.a != e.b]
    capa = _capas([n.id for n in nodos], [(e.a, e.b) for e in otras])
    cols = defaultdict(list)
    for n in nodos:
        n.capa = capa[n.id]
        cols[n.capa].append(n)
    cadenas = []
    for e in otras:
        izq, der, pi, pd = (e.a, e.b, e.pa, e.pb) if capa[e.a] < capa[e.b] else (e.b, e.a, e.pb, e.pa)
        cad = [(por_id[izq], pi)]
        for c in range(capa[izq] + 1, capa[der]):  # reserva lugar en capas intermedias
            f = Nodo(("paso", id(e), c), 0, 14)
            f.capa = c
            cols[c].append(f)
            cad.append((f, 7))
        cad.append((por_id[der], pd))
        cadenas.append((e, cad))
    n_capas = max(cols, default=0) + 1
    vecinos = defaultdict(list)
    for _, cad in cadenas:
        for (u, pu), (v, pv) in zip(cad, cad[1:]):
            pu, pv = u.h / 2 if pu is None else pu, v.h / 2 if pv is None else pv
            vecinos[u.id].append((v, pv, pu))
            vecinos[v.id].append((u, pu, pv))

    for c in range(n_capas):
        y = 0
        for n in cols[c]:
            n.y, y = y, y + n.h + sep_y

    def ideal(n, hacia):
        v = [m.y + pm - pn for m, pm, pn in vecinos[n.id] if hacia is None or m.capa == n.capa + hacia]
        return sum(v) / len(v) if v else None

    for vuelta in range(12):
        orden = range(n_capas) if vuelta % 2 == 0 else range(n_capas - 1, -1, -1)
        for c in orden:
            hacia = (-1 if vuelta % 2 == 0 else 1) if vuelta < 6 else None
            quiere = {n.id: ideal(n, hacia) for n in cols[c]}
            quiere = {k: (v if v is not None else next(n.y for n in cols[c] if n.id == k)) for k, v in quiere.items()}
            if vuelta < 8:
                cols[c].sort(key=lambda n: quiere[n.id] + n.h / 2)
            # Coloca en orden sin solapar y reparte el desplazamiento.
            ys, piso = [], None
            for n in cols[c]:
                y = quiere[n.id] if piso is None else max(piso, quiere[n.id])
                ys.append(y)
                piso = y + n.h + sep_y
            desv = [y - quiere[n.id] for y, n in zip(ys, cols[c])]
            corr = sum(desv) / len(desv) if desv else 0
            for y, n in zip(ys, cols[c]):
                n.y = y - corr
    minimo = min((n.y for c in range(n_capas) for n in cols[c]), default=0)
    for c in range(n_capas):
        for n in cols[c]:
            n.y = red(n.y - minimo + margen)
    for _ in range(3):  # un quiebre de pocos píxeles parece un error: se endereza si hay lugar
        for c in range(1, n_capas):
            for i, n in enumerate(cols[c]):
                d = min((red(m.y + pm) - red(n.y + pn) for m, pm, pn in vecinos[n.id] if m.capa == c - 1), key=abs, default=0)
                piso = cols[c][i - 1].y + cols[c][i - 1].h + 10 if i else margen - 8
                techo = cols[c][i + 1].y - 10 if i + 1 < len(cols[c]) else 1e9
                if 0 < abs(d) <= 10 and n.y + d >= piso and n.y + d + n.h <= techo:
                    n.y += d

    # Calles: cada punto de salida tiene su carril; lo que sale del mismo punto comparte tronco.
    calles = defaultdict(lambda: defaultdict(list))
    for e, cad in cadenas:
        for (u, pu), (v, pv) in zip(cad, cad[1:]):
            y1, y2 = red(u.y + (u.h / 2 if pu is None else pu)), red(v.y + (v.h / 2 if pv is None else pv))
            clave = (u.id, red(y1)) if e.datos.get("tronco", "a") == "a" and u.id in (e.a,) or not isinstance(u.id, str) else (v.id, red(y2), "d")
            if isinstance(u.id, tuple):
                clave = (u.id, 0)
            calles[u.capa][clave].append((e, u, v, y1, y2))
    x, carril = margen, {}
    for c in range(n_capas):
        for n in cols[c]:
            n.x = x
        ancho = max((n.w for n in cols[c]), default=0)
        claves = list(calles[c])
        rectas = {k for k in claves if all(abs(t[3] - t[4]) < 1 for t in calles[c][k])}
        curvas = _ordenar([k for k in claves if k not in rectas], calles[c])
        paso = 14
        ancho_calle = max(calle, 28 + paso * max(0, len(curvas) - 1) + 28) + ancho_rotulo
        for i, k in enumerate(curvas):
            carril[(c, k)] = x + ancho + 28 + i * paso
        for n in cols[c]:  # los pasos cruzan la columna completa
            if isinstance(n.id, tuple):
                n.w = ancho
        x += ancho + (ancho_calle if c < n_capas - 1 else 0)
    for e, cad in cadenas:
        pts = []
        for (u, pu), (v, pv) in zip(cad, cad[1:]):
            y1, y2 = red(u.y + (u.h / 2 if pu is None else pu)), red(v.y + (v.h / 2 if pv is None else pv))
            k = next(k for k, l in calles[u.capa].items() if any(t[0] is e and t[1] is u for t in l))
            pts.append((u.x + u.w, y1))
            if abs(y1 - y2) >= 1:
                m = carril[(u.capa, k)]
                pts += [(m, y1), (m, y2)]
            pts.append((v.x, y2))
        e.puntos = pts if cad[0][0].id == e.a else pts[::-1]
        medio = cad[1][0] if cad[0][0].id == e.a else cad[-2][0]
        e.rotulo_en = [(medio.x, medio.y + 7), (medio.x + medio.w, medio.y + 7)] if len(cad) > 2 else e.puntos[-2:]
    extra = 0
    for i, e in enumerate(propias):
        n = por_id[e.a]
        y1, y2 = n.y + (e.pa if e.pa is not None else n.h / 3), n.y + (e.pb if e.pb is not None else n.h * 2 / 3)
        m = n.x + n.w + 24
        e.puntos = [(n.x + n.w, y1), (m, y1), (m, y2), (n.x + n.w, y2)]
        extra = max(extra, m + 12 - x) if n.capa == n_capas - 1 else extra
    alto = max((n.y + n.h for c in range(n_capas) for n in cols[c]), default=0) + margen
    return red(x + margen + extra), red(alto)


def _repartir(nodos, aristas, esp):
    """Da a cada arista su propio punto en el borde del nodo, en el orden en que se alejan."""
    lados, por_id = defaultdict(list), {n.id: n for n in nodos}
    for e in aristas:
        if e.a == e.b:
            continue
        for quien, p, campo in ((e.a, e.puntos, "pa"), (e.b, e.puntos[::-1], "pb")):
            n = por_id[quien]
            destino = next((y for _, y in p if y != p[0][1]), p[0][1])
            lados[quien, p[0][0] > n.x + n.w / 2].append((destino, p[-1][1], e, campo))
    for (quien, _), l in lados.items():
        por_id[quien].h = max(por_id[quien].h, esp * len(l) + 10)
    for (quien, _), l in lados.items():
        l.sort(key=lambda x: x[:2])
        for i, (_, _, e, campo) in enumerate(l):
            setattr(e, campo, por_id[quien].h / 2 + (i - (len(l) - 1) / 2) * esp)


def _ordenar(claves, calle):
    """Orden de carriles con menos cruces y sin líneas encimadas."""
    def costo(orden):
        pos, c = {k: i for i, k in enumerate(orden)}, 0
        tramos = [(pos[k], y1, y2) for k in orden for _, _, _, y1, y2 in calle[k]]
        for i, (p, a1, a2) in enumerate(tramos):
            for q, b1, b2 in tramos[i + 1:]:
                if p == q:
                    continue
                (l, l1, l2), (r, r1, r2) = sorted([(p, a1, a2), (q, b1, b2)])
                c += min(l1, l2) < r1 < max(l1, l2)      # la salida del derecho cruza el carril izquierdo
                c += min(r1, r2) < l2 < max(r1, r2)      # la llegada del izquierdo cruza el derecho
                c += 6 * (abs(l2 - r1) < 5)
        return c
    base = sorted(claves, key=lambda k: calle[k][0][3])
    if len(base) <= 6:
        return list(min(permutations(base), key=costo)) if base else []
    mejora = True
    while mejora:
        mejora = False
        for i in range(len(base) - 1):
            otro = base[:i] + [base[i + 1], base[i]] + base[i + 2:]
            if costo(otro) < costo(base):
                base, mejora = otro, True
    return base


def _camino(pts, r=6):
    limpio = [pts[0]]
    for p in pts[1:]:
        if p != limpio[-1]:
            limpio.append(p)
    d = "M%g %g" % limpio[0]
    for (x0, y0), (x1, y1), (x2, y2) in zip(limpio, limpio[1:], limpio[2:]):
        l1, l2 = abs(x1 - x0) + abs(y1 - y0), abs(x2 - x1) + abs(y2 - y1)
        q = min(r, l1 / 2, l2 / 2)
        sx, sy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        tx, ty = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        d += " L%g %g Q%g %g %g %g" % (x1 - sx * q, y1 - sy * q, x1, y1, x1 + tx * q, y1 + ty * q)
    return d + " L%g %g" % limpio[-1]


def _svg(w, h, cuerpo, titulo, clase, id):
    return ('<div class="lienzo" tabindex="0" role="region" aria-label="%s"><svg class="%s" viewBox="0 0 %d %d" width="%d" style="min-width:%dpx" role="img" aria-labelledby="%s">'
            '<title id="%s">%s</title>%s</svg></div>') % (escape(titulo), clase, w, h, w, round(w * 0.74), id, id, escape(titulo), cuerpo)


# --- Tablas ---------------------------------------------------------------------------------------------------

def _filas(t, relacionadas, maximo):
    clave = [c for c in t.columnas if c.pk or c.nombre in relacionadas]
    resto = [c for c in t.columnas if c not in clave]
    # Primero lo que explica la tabla: con nota, única u obligatoria; al final, fechas de registro.
    resto.sort(key=lambda c: (bool(re.search(r"(creado|actualizado|created|updated|deleted|borrado)", c.nombre)), not c.nota, not c.unica, not c.obligatoria))
    ver = clave + resto[:max(0, maximo - len(clave))]
    return [c for c in t.columnas if c in ver]


def dibujar_tablas(e, tablas, titulo, id, max_filas=7):
    """Tablas del grupo completas; las de otros grupos, como referencia de una línea."""
    dentro = [t for t in tablas if t in e.tablas]
    refs = [r for r in e.refs if r.hija in dentro or (r.padre in dentro and r.hija in dentro)]
    fuera = sorted({r.padre for r in refs if r.padre not in dentro})
    nodos, filas = [], {}
    for n in dentro:
        t = e.tablas[n]
        usadas = {c for r in e.refs for c in (r.cols_hija if r.hija == n else []) + (r.cols_padre if r.padre == n and r.hija in dentro else [])}
        fs = _filas(t, usadas, max_filas)
        faltan = len(t.columnas) - len(fs)
        w = max([ancho_texto(t.corto, 14) + 36, *(34 + ancho_texto(c.nombre) + 22 + min(ancho_texto(c.tipo, 11), 96) + 14 for c in fs), 150])
        filas[n] = fs
        nodos.append(Nodo(n, round(min(w, 290)), ALTO_CAB + ALTO_FILA * (len(fs) + (faltan > 0)) + 6, (t, faltan)))
    for n in fuera:
        nodos.append(Nodo(n, round(min(max(ancho_texto(e.tablas[n].corto) + 30, 90), 240)), 30, None))

    def puerto(tabla, col):
        fs = filas.get(tabla)
        if fs is None:
            return 15
        i = next((i for i, c in enumerate(fs) if c.nombre == col), None)
        return ALTO_CAB / 2 if i is None else ALTO_CAB + ALTO_FILA * i + ALTO_FILA / 2 + 2

    aristas = [Arista(r.padre, r.hija, puerto(r.padre, r.cols_padre[0]), puerto(r.hija, r.cols_hija[0]), ref=r) for r in refs]
    w, h = distribuir(nodos, aristas)
    s = []
    for a in aristas:
        r = a.datos["ref"]
        (x1, y1), (px, _) = a.puntos[0], a.puntos[1]
        (x2, y2), (qx, _) = a.puntos[-1], a.puntos[-2]
        d1, d2 = 1 if px > x1 else -1, 1 if qx > x2 else -1
        pata = "" if r.uno_a_uno else "M%g %g L%g %g M%g %g L%g %g" % (x2 + d2 * 10, y2, x2, y2 - 5, x2 + d2 * 10, y2, x2, y2 + 5)
        barra = "M%g %g V%g" % (x1 + d1 * 7, y1 - 5, y1 + 5) + (" M%g %g V%g" % (x2 + d2 * 7, y2 - 5, y2 + 5) if r.uno_a_uno else "")
        borra = r.al_borrar.lower() == "cascade"
        desc = "%s.%s → %s%s" % (e.tablas[r.hija].corto, ", ".join(r.cols_hija), e.tablas[r.padre].corto, ". Al borrar, se borran también." if borra else "")
        s.append('<g class="rel%s" data-a="%s" data-b="%s"><title>%s</title><path class="trazo" d="%s"/><path class="punta" d="%s %s"/></g>'
                 % (" cascada" if borra else "", escape(r.padre), escape(r.hija), escape(desc), _camino(a.puntos), barra, pata))
    for n in nodos:
        nombre = e.tablas[n.id].corto
        if n.datos is None:
            s.append('<g class="tabla externa" data-tabla="%s" tabindex="0" role="button" aria-label="%s, de otro grupo"><rect x="%g" y="%g" width="%g" height="%g" rx="4"/><text x="%g" y="%g">%s</text></g>'
                     % (escape(n.id), escape(nombre), n.x, n.y, n.w, n.h, n.x + 14, n.y + 20, escape(recortar(nombre, n.w - 24))))
            continue
        t, faltan = n.datos
        g = ['<g class="tabla" data-tabla="%s" tabindex="0" role="button" aria-label="Ver detalle de %s"><rect class="caja" x="%g" y="%g" width="%g" height="%g" rx="4"/>' % (escape(n.id), escape(nombre), n.x, n.y, n.w, n.h),
             '<path class="cab" d="M%g %g h%g"/><text class="nom" x="%g" y="%g">%s</text>' % (n.x, n.y + ALTO_CAB, n.w, n.x + 14, n.y + 22, escape(recortar(nombre, n.w - 26, 14)))]
        for i, c in enumerate(filas[n.id]):
            y = n.y + ALTO_CAB + ALTO_FILA * i + 18
            marca = "PK" if c.pk else "FK" if c.fk else ""
            tipo = recortar(c.tipo, 96, 11)
            if marca:
                g.append('<text class="marca" x="%g" y="%g">%s</text>' % (n.x + 11, y, marca))
            g.append('<text class="col%s" x="%g" y="%g">%s</text><text class="tipo" x="%g" y="%g">%s</text>'
                     % (" pk" if c.pk else "", n.x + 34, y, escape(recortar(c.nombre, n.w - 60 - ancho_texto(tipo, 11))), n.x + n.w - 12, y, escape(tipo)))
        if faltan:
            g.append('<text class="mas" x="%g" y="%g">y %d más</text>' % (n.x + 34, n.y + ALTO_CAB + ALTO_FILA * len(filas[n.id]) + 18, faltan))
        s.append("".join(g) + "</g>")
    return _svg(w, h, "".join(s), titulo, "er", id)


# --- Mermaid: flowchart y sequenceDiagram ----------------------------------------------------------------------

class NoAdmitido(ValueError):
    pass


FORMAS = [(r"\[\((.*?)\)\]", "datos"), (r"\(\[(.*?)\]\)", "borde"), (r"\[\[(.*?)\]\]", "caja"), (r"\(\((.*?)\)\)", "borde"),
          (r"\{\{(.*?)\}\}", "caja"), (r"\{(.*?)\}", "decision"), (r"\[(.*?)\]", "caja"), (r"\((.*?)\)", "borde"), (r">(.*?)\]", "caja")]
FLECHA = re.compile(r"\s*(?:(<)?(--|==|-\.)\s*(?:\"([^\"]*)\"|([^\s\-=.>|][^|>]*?))\s*(?:-->|==>|\.->|---|===|-\.-)|(<)?(-{2,3}>|={2,3}>|-\.+->|-{3,}|={3,}|-\.+-|--[ox]))\s*(?:\|\"?([^|\"]*)\"?\|)?\s*")


def _limpiar(t):
    t = re.sub(r"<br\s*/?>", " ", t.strip().strip('"'), flags=re.I)
    return re.sub(r"<[^>]+>|[*`]", "", t).replace("#quot;", '"').strip()


def dibujar_flujo(codigo, titulo, id):
    lineas = [l.split("%%")[0].strip().rstrip(";") for l in codigo.strip().split("\n")]
    lineas = [l for l in lineas if l]
    m = re.match(r"(?:flowchart|graph)\s*(\w\w)?", lineas[0])
    if not m:
        raise NoAdmitido(lineas[0].split()[0])
    vertical = (m.group(1) or "TD") in ("TD", "TB", "BT")
    nodos, grupo_de, pila, enlaces = {}, {}, [], []

    def tomar(s):
        k = re.match(r"\s*([\w\u00C0-\uFFFF.-]*[\w\u00C0-\uFFFF])", s)
        if not k:
            raise NoAdmitido("no entiendo «%s»" % s[:30])
        i, s = k.group(1), s[k.end():]
        for rx, forma in FORMAS:
            f = re.match(rx, s)
            if f:
                nodos[i] = (_limpiar(f.group(1)), forma)
                s = s[f.end():]
                break
        else:
            nodos.setdefault(i, (i, "caja"))
        s = re.sub(r"^:::\w+", "", s)
        if pila:
            grupo_de.setdefault(i, pila[-1])
        return i, s

    def lista(s):
        ids = []
        while True:
            i, s = tomar(s)
            ids.append(i)
            if not re.match(r"\s*&", s):
                return ids, s
            s = s.split("&", 1)[1]

    for l in lineas[1:]:
        if re.match(r"(classDef|class|style|linkStyle|click|direction|accTitle|accDescr)\b", l):
            continue
        k = re.match(r"subgraph\s+(?:[\w-]+\s*\[(.*)\]|(.*))$", l)
        if k:
            pila.append(_limpiar(k.group(1) or k.group(2) or ""))
            continue
        if l == "end":
            pila and pila.pop()
            continue
        izq, s = lista(l)
        while s.strip():
            f = FLECHA.match(s)
            if not f or not f.group(0).strip():
                raise NoAdmitido("no entiendo «%s»" % s.strip()[:30])
            der, resto = lista(s[f.end():])
            rot = _limpiar(f.group(3) or f.group(4) or f.group(7) or "")
            cuerpo = f.group(0)
            for a in izq:
                for b in der:
                    enlaces.append(Arista(a, b, rotulo=rot, punteada="-." in cuerpo, punta=">" in cuerpo.split("|")[0], tronco="no"))
            izq, s = der, resto
    ns = []
    for i, (t, forma) in nodos.items():
        renglones = _partir(t, 168, 14)
        sub = grupo_de.get(i, "")
        w = max([ancho_texto(r, 14) for r in renglones] + [ancho_texto(sub, 11.5), 60]) + 32 + (16 if forma == "decision" else 0)
        ns.append(Nodo(i, round(w), 20 + 18 * len(renglones) + (16 if sub else 0), (renglones, forma, sub)))
    rotulos = max([ancho_texto(a.datos["rotulo"], 12) for a in enlaces], default=0)
    if vertical:
        for n in ns:
            n.w, n.h = n.h, n.w
    dims = dict(sep_y=max(30, rotulos * 0.9 if vertical else 30), calle=52, ancho_rotulo=(20 if rotulos else 0) if vertical else rotulos)
    distribuir(ns, enlaces, **dims)
    _repartir(ns, enlaces, (min(rotulos + 14, 110) if vertical else 21) if rotulos else 16)
    w, h = distribuir(ns, enlaces, **dims)
    if vertical:
        w, h = h, w
        for n in ns:
            n.x, n.y, n.w, n.h = n.y, n.x, n.h, n.w
        for a in enlaces:
            a.puntos = [(y, x) for x, y in a.puntos]
            a.rotulo_en = [(y, x) for x, y in getattr(a, "rotulo_en", [])]
    s = []
    for a in enlaces:
        (x1, y1), (x2, y2) = a.puntos[:2]  # nace dentro del nodo, para que no quede separada en los rombos
        ini = (x1 - 10 * ((x2 > x1) - (x2 < x1)), y1 - 10 * ((y2 > y1) - (y2 < y1)))
        s.append('<path class="trazo%s" d="%s"/>' % (" punteada" if a.datos["punteada"] else "", _camino([ini, *a.puntos[1:]])))
        if a.datos["punta"]:
            s.append(_punta(a.puntos))
    for n in ns:
        ren, forma, sub = n.datos
        rx = {"borde": n.h / 2, "datos": 4}.get(forma, 4)
        if forma == "decision":
            s.append('<g class="nodo decision"><path class="fig" d="M%g %g l12 %g h%g l12 %g l-12 %g h%g Z"/>' % (n.x, n.y + n.h / 2, -n.h / 2, n.w - 24, n.h / 2, n.h / 2, 24 - n.w))
        else:
            s.append('<g class="nodo %s"><rect x="%g" y="%g" width="%g" height="%g" rx="%g"/>' % (forma, n.x, n.y, n.w, n.h, rx))
        if forma == "datos":
            s.append('<path class="doble" d="M%g %g h%g"/>' % (n.x, n.y + 5, n.w))
        y = n.y + (n.h - 18 * len(ren) - (16 if sub else 0)) / 2 + 14 + (16 if sub else 0)
        if sub:
            s.append('<text class="sub" x="%g" y="%g">%s</text>' % (n.x + n.w / 2, y - 18, escape(sub)))
        for i, r in enumerate(ren):
            s.append('<text x="%g" y="%g">%s</text>' % (n.x + n.w / 2, y + 18 * i, escape(r)))
        s.append("</g>")
    for a in enlaces:  # rótulos al final, sobre su propia máscara, en el tramo que llega
        if a.datos["rotulo"]:
            (x1, y1), (x2, y2) = getattr(a, "rotulo_en", None) or a.puntos[1:3]
            t = a.datos["rotulo"]
            an = ancho_texto(t, 12) + 10
            cx, cy = (x1 + x2) / 2 - (4 if x2 > x1 else 0), (y1 + y2) / 2 - (4 if y2 > y1 and vertical else 0)
            s.append('<g class="rot"><rect x="%g" y="%g" width="%g" height="18"/><text x="%g" y="%g">%s</text></g>' % (cx - an / 2, cy - 9, an, cx, cy + 4, escape(t)))
    return _svg(round(w), round(h), "".join(s), titulo, "flujo", id)


def _punta(p):
    (x1, y1), (x, y) = p[-2], p[-1]
    dx, dy = (x > x1) - (x < x1), (y > y1) - (y < y1)
    return '<path class="flecha" d="M%g %g L%g %g L%g %g Z"/>' % (x, y, x - dx * 9 - dy * 4.5, y - dy * 9 - dx * 4.5, x - dx * 9 + dy * 4.5, y - dy * 9 + dx * 4.5)


def _partir(t, maximo, px):
    res, act = [], ""
    for p in t.split():
        if act and ancho_texto(act + " " + p, px) > maximo:
            res.append(act)
            act = p
        else:
            act = (act + " " + p).strip()
    return res + [act] if act else res or [""]


def dibujar_secuencia(codigo, titulo, id):
    """Devuelve (svg, pasos) con los pasos como texto, para leerlos sin el diagrama."""
    lineas = [l.strip() for l in codigo.strip().split("\n")]
    if not lineas or not lineas[0].startswith("sequenceDiagram"):
        raise NoAdmitido(lineas[0].split()[0] if lineas else "vacío")
    actores, eventos, pila = {}, [], []
    for l in lineas[1:]:
        l = l.split("%%")[0].strip()
        if not l or re.match(r"(autonumber|activate|deactivate|title|acc\w+|rect|links?)\b", l):
            if l.startswith("rect"):
                pila.append("rect")
            continue
        m = re.match(r"(?:create\s+)?(?:participant|actor)\s+(\S+)(?:\s+as\s+(.+))?$", l)
        if m:
            actores[m.group(1)] = _limpiar(m.group(2) or m.group(1))
            continue
        m = re.match(r"(alt|opt|loop|par|critical|break)\b\s*(.*)", l)
        if m:
            pila.append(m.group(1))
            eventos.append(("abre", {"alt": "Si:", "opt": "Solo si:", "loop": "Se repite:", "par": "A la vez:", "critical": "Crítico:", "break": "Se corta si:"}[m.group(1)], _limpiar(m.group(2))))
            continue
        m = re.match(r"(else|and|option)\b\s*(.*)", l)
        if m:
            eventos.append(("sino", "Si no:" if m.group(1) == "else" else "Y también:", _limpiar(m.group(2))))
            continue
        if l == "end":
            if pila and pila.pop() != "rect":
                eventos.append(("cierra",))
            continue
        m = re.match(r"[Nn]ote\s+(?:over|left of|right of)\s+([^:]+):\s*(.+)$", l)
        if m:
            quien = [q.strip() for q in m.group(1).split(",")]
            [actores.setdefault(q, q) for q in quien]
            eventos.append(("nota", quien, _limpiar(m.group(2))))
            continue
        m = re.match(r"(.+?)\s*(<<-->>|<<->>|-->>|->>|--\)|-\)|--x|-x|-->|->)\s*([+-]?)(.+?)\s*:\s*(.*)$", l)
        if not m:
            raise NoAdmitido("no entiendo «%s»" % l[:30])
        a, op, _, b, t = m.groups()
        actores.setdefault(a, a)
        actores.setdefault(b, b)
        eventos.append(("msj", a, b, _limpiar(t), op.startswith("--"), ")" in op, "x" in op))
    ids = list(actores)
    pos = {a: i for i, a in enumerate(ids)}
    cab = {a: _partir(actores[a], 130, 14) for a in ids}
    anc = [max(ancho_texto(r, 14) for r in cab[a]) + 28 for a in ids]
    sep = [max(120, (anc[i] + anc[i + 1]) / 2 + 24) for i in range(len(ids) - 1)]
    for ev in eventos:
        if ev[0] == "msj" and ev[1] != ev[2]:
            i, j = sorted((pos[ev[1]], pos[ev[2]]))
            falta = min(ancho_texto(ev[3], 13) + 46, 270) - sum(sep[i:j])
            if falta > 0:
                for k in range(i, j):
                    sep[k] += falta / (j - i)
    xs = [anc[0] / 2 + 16 if ids else 0]
    for v in sep:
        xs.append(xs[-1] + v)
    propio = any(ev[0] == "msj" and ev[1] == ev[2] and pos[ev[1]] == len(ids) - 1 for ev in eventos)
    W = xs[-1] + anc[-1] / 2 + (150 if propio else 0) + 16
    alto_cab = 18 * max(map(len, cab.values())) + 18
    y, s, pasos, abiertos, n = alto_cab + 34, [], [], [], 0
    for ev in eventos:
        if ev[0] == "msj":
            _, a, b, t, vuelta, asinc, falla = ev
            n += 1
            x1, x2 = xs[pos[a]], xs[pos[b]]
            pasos.append((len(abiertos), "%s → %s: %s" % (actores[a], actores[b], t) if a != b else "%s: %s" % (actores[a], t)))
            clase = "msj" + (" punteada" if vuelta or asinc else "") + (" falla" if falla else "")
            if a == b:
                ren = _partir(t, 140, 13)
                s.append('<g class="%s"><path class="trazo" d="M%g %g h22 v20 h-20"/>%s%s</g>' % (clase, x1, y, _punta([(x1 + 22, y + 20), (x1 + 2, y + 20)]),
                         "".join('<text class="ini" x="%g" y="%g">%s</text>' % (x1 + 30, y + 14 + 16 * i, escape(r)) for i, r in enumerate(ren))))
                y += 34 + 16 * len(ren)
                continue
            ren = _partir(t, abs(x2 - x1) - 40, 13)
            y += 16 * (len(ren) - 1)
            signo = 1 if x2 > x1 else -1
            s.append('<g class="%s">%s<path class="trazo" d="M%g %g H%g"/>%s<circle cx="%g" cy="%g" r="9"/><text class="num" x="%g" y="%g">%d</text></g>'
                     % (clase, "".join('<text x="%g" y="%g">%s</text>' % ((x1 + x2) / 2 + signo * 5, y - 8 - 16 * (len(ren) - 1 - i), escape(r)) for i, r in enumerate(ren)),
                        x1, y, x2 - signo, _punta([(x1, y), (x2 - signo, y)]), x1, y, x1, y + 4, n))
            y += 42
        elif ev[0] == "nota":
            a, b = min(pos[q] for q in ev[1]), max(pos[q] for q in ev[1])
            ren = _partir(ev[2], max(xs[b] - xs[a], 0) + 150, 12.5)
            an = max(ancho_texto(r, 12.5) for r in ren) + 22
            cx = min(max((xs[a] + xs[b]) / 2, an / 2 + 4), W - an / 2 - 4)
            s.append('<g class="nota"><rect x="%g" y="%g" width="%g" height="%g" rx="3"/>%s</g>' % (cx - an / 2, y - 18, an, 16 * len(ren) + 12,
                     "".join('<text x="%g" y="%g">%s</text>' % (cx, y - 1 + 16 * i, escape(r)) for i, r in enumerate(ren))))
            pasos.append((len(abiertos), "Nota: " + ev[2]))
            y += 16 * len(ren) + 26
        elif ev[0] == "abre":
            abiertos.append((y - 14, len(abiertos)))
            s.append('<text class="cond" x="%g" y="%g">%s %s</text>' % (14 + 8 * len(abiertos), y + 4, escape(ev[1]), escape(ev[2])))
            pasos.append((len(abiertos) - 1, "%s %s" % (ev[1], ev[2])))
            y += 44
        elif ev[0] == "sino" and abiertos:
            niv = len(abiertos) - 1
            s.append('<path class="corte" d="M%g %g H%g"/><text class="cond" x="%g" y="%g">%s %s</text>' % (4 + 8 * niv, y - 16, W - 4 - 8 * niv, 14 + 8 * len(abiertos), y + 4, escape(ev[1]), escape(ev[2])))
            pasos.append((niv, "%s %s" % (ev[1], ev[2])))
            y += 44
        elif ev[0] == "cierra" and abiertos:
            y0, niv = abiertos.pop()
            s.insert(0, '<rect class="marco" x="%g" y="%g" width="%g" height="%g" rx="4"/>' % (4 + 8 * niv, y0, W - 8 - 16 * niv, y - y0 - 12))
            y += 18
    H = y
    vidas = "".join('<path class="vida" d="M%g %g V%g"/>' % (x, alto_cab + 4, H - 4) for x in xs)
    marcos = [x for x in s if x.startswith('<rect class="marco"')]
    s = [x for x in s if not x.startswith('<rect class="marco"')]
    cabs = "".join('<g class="actor"><rect x="%g" y="4" width="%g" height="%g" rx="4"/>%s</g>' % (xs[i] - anc[i] / 2, anc[i], alto_cab,
                   "".join('<text x="%g" y="%g">%s</text>' % (xs[i], 26 + 18 * k + (alto_cab - 18 - 18 * len(cab[a])) / 2, escape(r)) for k, r in enumerate(cab[a]))) for i, a in enumerate(ids))
    return _svg(round(W), round(H), "".join(marcos) + vidas + cabs + "".join(s), titulo, "secuencia", id), pasos
