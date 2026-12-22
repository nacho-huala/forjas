#!/usr/bin/env python3
"""Lee DBML y ayuda a elegir qué mostrar de una base grande. Solo biblioteca estándar.

Uso: esquema.py ARCHIVO.dbml [...]     lista tablas por relevancia y propone grupos
Admite el DBML que generan `sql2dbml` y `db2dbml`: esquemas, notas, índices, referencias en línea,
aparte o compuestas, enums y TableGroup.
"""
import re
import signal
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field

MAX_TABLAS = 8  # por diagrama: con más, se deja de leer


@dataclass
class Columna:
    nombre: str
    tipo: str
    pk: bool = False
    unica: bool = False
    obligatoria: bool = False
    defecto: str = ""
    nota: str = ""
    fk: str = ""  # tabla referida


@dataclass
class Tabla:
    nombre: str
    columnas: list = field(default_factory=list)
    indices: list = field(default_factory=list)
    nota: str = ""

    @property
    def corto(self):
        return self.nombre[7:] if self.nombre.startswith("public.") else self.nombre


@dataclass
class Ref:
    padre: str
    cols_padre: list
    hija: str
    cols_hija: list
    uno_a_uno: bool = False
    al_borrar: str = ""


@dataclass
class Grupo:
    nombre: str
    tablas: list
    nota: str = ""


@dataclass
class Esquema:
    tablas: dict = field(default_factory=dict)
    refs: list = field(default_factory=list)
    grupos: list = field(default_factory=list)
    enums: dict = field(default_factory=dict)
    avisos: list = field(default_factory=list)


TOK = re.compile(r"""
    (?P<com>//[^\n]*|/\*.*?\*/) | (?P<tri>'''.*?''') | (?P<cad>'(?:\\.|[^'\\])*') | (?P<exp>`[^`]*`) |
    (?P<id>"[^"]*"|[A-Za-z_\u00C0-\uFFFF0-9][\w$\u00C0-\uFFFF]*) | (?P<nl>\n) | (?P<op><>|\?|[<>\-{}\[\]().,:~*=+/]) | (?P<ws>[ \t\r]+) | (?P<otro>.)
""", re.X | re.S)


def _tokens(txt):
    return [(m.lastgroup, m.group()) for m in TOK.finditer(txt) if m.lastgroup not in ("com", "ws")]


def _valor(tipo, v):
    if tipo == "tri":
        lineas = v[3:-3].strip("\n").split("\n")
        sangria = min((len(l) - len(l.lstrip()) for l in lineas if l.strip()), default=0)
        return "\n".join(l[sangria:] for l in lineas).strip()
    if tipo == "cad":
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    return v[1:-1] if tipo == "exp" or tipo == "id" and v.startswith('"') else v


class _Lector:
    def __init__(self, txt):
        self.t, self.i, self.e = _tokens(txt), 0, Esquema()

    def ver(self, salto=0):
        j = self.i + salto
        return self.t[j] if j < len(self.t) else ("fin", "")

    def tomar(self):
        x = self.ver()
        self.i += 1
        return x

    def saltar_nl(self):
        while self.ver()[0] == "nl":
            self.i += 1

    def es(self, v):
        return self.ver()[1] == v

    def nombre(self):
        """a, a.b, "a"."b" → partes"""
        partes = [_valor(*self.tomar())]
        while self.es(".") and self.ver(1)[0] == "id":
            self.i += 1
            partes.append(_valor(*self.tomar()))
        return partes

    @staticmethod
    def completo(partes):
        return ".".join(partes if len(partes) > 1 else ["public", *partes])

    def ajustes(self):
        """[a, b: valor, ref: > x.y] → [(clave, tokens)]"""
        if not self.es("["):
            return []
        self.i += 1
        res, act, nivel = [], [], 0
        while self.ver()[0] != "fin":
            k, v = self.tomar()
            if v == "]" and nivel == 0:
                break
            nivel += (v in "([" and k == "op") - (v in ")]" and k == "op")
            if v == "," and nivel == 0:
                res.append(act)
                act = []
            elif k != "nl":
                act.append((k, v))
        res.append(act)
        fuera = []
        for a in filter(None, res):
            c = next((n for n, x in enumerate(a) if x[1] == ":"), None)
            clave = " ".join(x[1] for x in (a if c is None else a[:c])).lower()
            fuera.append((clave, [] if c is None else a[c + 1:]))
        return fuera

    def bloque_ignorado(self):
        nivel = 0
        while self.ver()[0] != "fin":
            v = self.tomar()[1]
            nivel += (v == "{") - (v == "}")
            if nivel == 0 and v == "}":
                return

    def operador(self, t):
        """`<`, `>`, `-`, `<>` con marcas opcionales `?` a los lados."""
        n = 0
        while n < len(t) and t[n][1] in ("?", "<", ">", "-", "<>"):
            n += 1
        return "".join(x[1] for x in t[:n]).replace("?", ""), t[n:]

    def agregar_ref(self, a, cols_a, op, b, cols_b, ajustes=()):
        borrar = next((" ".join(x[1] for x in v) for k, v in ajustes if k == "delete"), "")
        if op in (">", "-"):  # a es la hija; en `-` se toma la izquierda como hija
            r = Ref(b, cols_b, a, cols_a, op == "-", borrar)
        elif op == "<":
            r = Ref(a, cols_a, b, cols_b, False, borrar)
        else:
            self.e.avisos.append("Relación %s entre %s y %s sin dibujar: modela la tabla intermedia" % (op or "?", a, b))
            return
        self.e.refs.append(r)

    def extremo(self):
        """esquema.tabla.columna o tabla.(a, b)"""
        partes = [_valor(*self.tomar())]
        while self.es("."):
            self.i += 1
            if self.es("("):
                self.i += 1
                cols = []
                while not self.es(")") and self.ver()[0] != "fin":
                    k, v = self.tomar()
                    if k == "id":
                        cols.append(_valor(k, v))
                self.i += 1
                return self.completo(partes), cols
            partes.append(_valor(*self.tomar()))
        return self.completo(partes[:-1]), [partes[-1]]

    def linea_ref(self):
        a, ca = self.extremo()
        ops = []
        while self.ver()[1] in ("?", "<", ">", "-", "<>"):
            ops.append(self.tomar())
        op, _ = self.operador(ops)
        b, cb = self.extremo()
        self.agregar_ref(a, ca, op, b, cb, self.ajustes())

    def leer(self):
        while self.ver()[0] != "fin":
            self.saltar_nl()
            k, v = self.ver()
            if k == "fin":
                break
            pal = v.lower()
            if pal == "table":
                self.i += 1
                self.tabla()
            elif pal == "ref":
                self.i += 1
                while self.ver()[0] == "id":
                    self.i += 1
                    if self.es("."):
                        self.i += 1
                if self.es("{"):
                    self.i += 1
                    self.saltar_nl()
                    while not self.es("}") and self.ver()[0] != "fin":
                        self.linea_ref()
                        self.saltar_nl()
                    self.i += 1
                elif self.es(":"):
                    self.i += 1
                    self.linea_ref()
            elif pal == "enum":
                self.i += 1
                n = self.completo(self.nombre())
                self.saltar_nl()
                self.i += 1
                vals = []
                while not self.es("}") and self.ver()[0] != "fin":
                    k, x = self.tomar()
                    if k == "id":
                        vals.append(_valor(k, x))
                        self.ajustes()
                self.i += 1
                self.e.enums[n] = vals
            elif pal == "tablegroup":
                self.i += 1
                self.grupo()
            else:
                while self.ver()[0] != "fin" and not self.es("{") and self.ver()[0] != "nl":
                    self.i += 1
                if self.es("{"):
                    self.bloque_ignorado()
        for r in self.e.refs:
            h = self.e.tablas.get(r.hija)
            for c in h.columnas if h else ():
                if c.nombre in r.cols_hija:
                    c.fk = r.padre
        for g in self.e.grupos:
            for t in [t for t in g.tablas if t not in self.e.tablas]:
                self.e.avisos.append("El grupo «%s» nombra %s, que no existe" % (g.nombre, t))
            g.tablas = [t for t in g.tablas if t in self.e.tablas]
        return self.e

    def grupo(self):
        g = Grupo(" ".join(self.nombre()), [])
        g.nota = next((_valor(*v[0]) for k, v in self.ajustes() if k == "note" and v), "")
        self.saltar_nl()
        self.i += 1
        while not self.es("}") and self.ver()[0] != "fin":
            k, v = self.ver()
            if v.lower() == "note" and self.ver(1)[1] in (":", "{"):
                g.nota = self.nota()
            elif k == "id":
                g.tablas.append(self.completo(self.nombre()))
            else:
                self.i += 1
        self.i += 1
        self.e.grupos.append(g)

    def nota(self):
        self.i += 1
        llave = self.es("{")
        self.i += 1
        self.saltar_nl()
        v = _valor(*self.tomar())
        self.saltar_nl()
        if llave:
            self.i += 1
        return v

    def tabla(self):
        t = Tabla(self.completo(self.nombre()))
        if self.ver()[1].lower() == "as":
            self.i += 2
        t.nota = next((_valor(*v[0]) for k, v in self.ajustes() if k == "note" and v), "")
        self.saltar_nl()
        self.i += 1
        while not self.es("}") and self.ver()[0] != "fin":
            k, v = self.ver()
            if k == "nl":
                self.i += 1
            elif v.lower() == "note" and self.ver(1)[1] in (":", "{"):
                t.nota = self.nota()
            elif v.lower() == "indexes" and (self.ver(1)[1] == "{" or self.ver(1)[0] == "nl"):
                self.i += 1
                self.saltar_nl()
                self.i += 1
                self.indices(t)
            elif k == "id" and self.ver(1)[0] == "id":
                self.columna(t)
            elif k == "id" and self.ver(1)[1] == "{":
                self.bloque_ignorado()
            else:
                while self.ver()[0] not in ("nl", "fin") and not self.es("}"):
                    self.i += 1
        self.i += 1
        self.e.tablas[t.nombre] = t

    def columna(self, t):
        c = Columna(_valor(*self.tomar()), "")
        tipo, nivel = "", 0
        while self.ver()[0] not in ("nl", "fin") and not (self.es("}") and nivel == 0):
            if self.es("[") and nivel == 0:
                if self.ver(1)[1] == "]":  # arreglo: text[]
                    self.i += 2
                    tipo += "[]"
                    continue
                break
            k, v = self.tomar()
            nivel += (v == "(") - (v == ")")
            tipo += (" " if tipo and k == "id" and tipo[-1].isalnum() else "") + _valor(k, v)
        c.tipo = tipo
        for clave, v in self.ajustes():
            if clave in ("pk", "primary key"):
                c.pk = c.obligatoria = True
            elif clave == "unique":
                c.unica = True
            elif clave == "not null":
                c.obligatoria = True
            elif clave == "default" and v:
                c.defecto = " ".join(_valor(*x) for x in v)
            elif clave == "note" and v:
                c.nota = _valor(*v[0])
            elif clave == "ref":
                op, resto = self.operador(v)
                partes = [_valor(*x) for x in resto if x[0] == "id"]
                if len(partes) >= 2:
                    self.agregar_ref(t.nombre, [c.nombre], op, self.completo(partes[:-1]), [partes[-1]])
        t.columnas.append(c)

    def indices(self, t):
        while not self.es("}") and self.ver()[0] != "fin":
            if self.ver()[0] == "nl":
                self.i += 1
                continue
            cols = []
            if self.es("("):
                self.i += 1
                while not self.es(")") and self.ver()[0] != "fin":
                    k, v = self.tomar()
                    if k in ("id", "exp"):
                        cols.append(_valor(k, v))
                self.i += 1
            else:
                cols.append(_valor(*self.tomar()))
            claves = [k for k, _ in self.ajustes()]
            if "pk" in claves:
                for c in t.columnas:
                    if c.nombre in cols:
                        c.pk = c.obligatoria = True
            else:
                t.indices.append((cols, "unique" in claves))
        self.i += 1


def leer_dbml(rutas):
    txt = "\n".join(open(r, encoding="utf-8").read() for r in rutas)
    e = _Lector(txt).leer()
    e.refs = [r for r in e.refs if r.padre in e.tablas and r.hija in e.tablas]
    return e


def relevancia(e):
    """Conexiones: cuenta más ser referida que referir."""
    c = Counter({t: 0 for t in e.tablas})
    for r in e.refs:
        if r.padre != r.hija:
            c[r.padre] += 2
            c[r.hija] += 1
    return c


def proponer_grupos(e, maximo=MAX_TABLAS):
    """Agrupa por esquema y, si no cabe, alrededor de las tablas más conectadas."""
    peso, vec = relevancia(e), defaultdict(set)
    for r in e.refs:
        vec[r.padre].add(r.hija)
        vec[r.hija].add(r.padre)
    por_esquema = defaultdict(list)
    for t in e.tablas:
        por_esquema[t.split(".")[0]].append(t)
    res = []
    for esq, ts in por_esquema.items():
        if len(ts) <= maximo:
            res.append(Grupo(esq, ts))
            continue
        libres = set(ts)
        while libres:
            centro = max(sorted(libres), key=lambda t: (len(vec[t] & libres), peso[t]))
            cerca = sorted(vec[centro] & libres - {centro}, key=lambda t: (-peso[t], t))[:maximo - 1]
            if not cerca:
                break
            res.append(Grupo("Alrededor de " + centro.split(".")[-1], [centro, *cerca]))
            libres -= {centro, *cerca}
        if libres:
            res.append(Grupo("Otras de " + esq, sorted(libres)))
    return res


def main():
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # permite `| head`
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    e = leer_dbml(sys.argv[1:])
    peso = relevancia(e)
    print("%d tablas, %d relaciones, %d grupos definidos\n" % (len(e.tablas), len(e.refs), len(e.grupos)))
    print("Más conectadas:")
    for t, n in peso.most_common(12):
        print("  %-40s la usan %d, usa %d" % (e.tablas[t].corto, sum(r.padre == t != r.hija for r in e.refs), sum(r.hija == t != r.padre for r in e.refs)))
    dentro = {t for g in e.grupos for t in g.tablas}
    fuera = [t for t in e.tablas if t not in dentro]
    for g in e.grupos:
        if len(g.tablas) > MAX_TABLAS:
            print("\nEl grupo «%s» tiene %d tablas: divídelo, el máximo legible es %d." % (g.nombre, len(g.tablas), MAX_TABLAS))
    if not e.grupos:
        print("\nPropuesta mecánica de grupos. Renómbralos por lo que significan en el negocio y descarta lo auxiliar:")
        for g in proponer_grupos(e):
            print('\nTableGroup "%s" {\n%s\n}' % (g.nombre, "\n".join("  " + t for t in g.tablas)))
    elif fuera:
        print("\nSin grupo (aparecen solo en la lista completa): " + ", ".join(e.tablas[t].corto for t in fuera))
    sin = [t.corto for t in e.tablas.values() if not t.nota]
    if sin:
        print("\n%d tablas sin nota que explique su propósito: %s" % (len(sin), ", ".join(sin[:20]) + ("…" if len(sin) > 20 else "")))
    for a in e.avisos:
        print("Aviso: " + a)


if __name__ == "__main__":
    main()
