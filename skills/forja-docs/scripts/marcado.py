"""Markdown → HTML, el subconjunto que usan los documentos del repo. Escapa todo HTML crudo."""
import re
from html import escape, unescape

ALERTAS = {"NOTE": "Nota", "TIP": "Consejo", "IMPORTANT": "Importante", "WARNING": "Advertencia", "CAUTION": "Cuidado"}


def ancla(t):
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", unescape(re.sub(r"<[^>]+>", "", t)).lower()).strip())  # como GitHub


def en_linea(t, enlace=None):
    """enlace(url) → url final, o None si no se debe enlazar."""
    guardado = []

    def guardar(h):
        guardado.append(h)
        return "\x00%d\x00" % (len(guardado) - 1)

    t = re.sub(r"(`+)(.+?)\1", lambda m: guardar("<code>%s</code>" % escape(m.group(2).strip())), t)
    t = re.sub(r"<!--.*?-->", "", t)

    def imagen(m):
        return guardar('<span class="img">%s</span>' % escape(m.group(1))) if m.group(1) else ""

    def ancla_md(m):
        url = m.group(2).strip("<>")
        dest = enlace(url) if enlace else url
        dentro = en_linea(m.group(1), enlace)
        if not dest or re.match(r"\s*(javascript|data|vbscript):", dest, re.I):
            return guardar(dentro)
        return guardar('<a href="%s"%s>%s</a>' % (escape(dest), ' rel="noopener"' if dest.startswith("http") else "", dentro))

    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)", imagen, t)
    t = re.sub(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)", ancla_md, t)
    t = re.sub(r"<(https?://[^>\s]+)>", lambda m: guardar('<a href="%s" rel="noopener">%s</a>' % (escape(m.group(1)), escape(m.group(1)))), t)
    t = escape(t, quote=False)
    t = re.sub(r"\*\*(\S(?:.*?\S)?)\*\*|__(\S(?:.*?\S)?)__", lambda m: "<strong>%s</strong>" % (m.group(1) or m.group(2)), t)
    t = re.sub(r"(?<![\w*])\*(\S(?:[^*]*?\S)?)\*(?![\w*])|(?<![\w_])_(\S(?:[^_]*?\S)?)_(?![\w_])", lambda m: "<em>%s</em>" % (m.group(1) or m.group(2)), t)
    t = re.sub(r"~~(.+?)~~", r"<del>\1</del>", t)
    while "\x00" in t:
        t = re.sub("\x00(\\d+)\x00", lambda m: guardado[int(m.group(1))], t)
    return t


def convertir(txt, enlace=None, bloque=None, nivel=0, prefijo=""):
    """bloque(lenguaje, codigo) → HTML propio o None. nivel: cuánto bajar los encabezados."""
    ls = re.sub(r"<!--.*?-->", "", txt, flags=re.S).replace("\t", "    ").split("\n")
    return "\n".join(_bloques(ls, enlace, bloque, nivel, prefijo))


ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def _bloques(ls, enlace, bloque, nivel, prefijo):
    res, i = [], 0
    lin = lambda t: en_linea(t, enlace)
    while i < len(ls):
        l = ls[i]
        if not l.strip():
            i += 1
            continue
        m = re.match(r"^\s*(```+|~~~+)\s*([\w+-]*)", l)
        if m:
            sang, cod = len(l) - len(l.lstrip()), []
            i += 1
            while i < len(ls) and not ls[i].strip().startswith(m.group(1)):
                cod.append(ls[i][sang:] if not ls[i][:sang].strip() else ls[i])
                i += 1
            i += 1
            propio = bloque(m.group(2).lower(), "\n".join(cod)) if bloque else None
            res.append(propio or '<pre tabindex="0"><code>%s</code></pre>' % escape("\n".join(cod)))
            continue
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", l)
        if m:
            n, t = min(6, len(m.group(1)) + nivel), lin(m.group(2))
            res.append('<h%d id="%s">%s</h%d>' % (n, escape(prefijo + ancla(t)), t, n))
            i += 1
            continue
        if re.match(r"^\s*([-*_])(\s*\1){2,}\s*$", l):
            res.append("<hr>")
            i += 1
            continue
        if l.lstrip().startswith(">"):
            cita = []
            while i < len(ls) and ls[i].lstrip().startswith(">"):
                cita.append(re.sub(r"^\s*> ?", "", ls[i]))
                i += 1
            m = re.match(r"\[!(\w+)\]\s*$", cita[0].strip())
            if m and m.group(1).upper() in ALERTAS:
                k = m.group(1).upper()
                res.append('<div class="aviso %s"><strong>%s</strong>%s</div>' % (k.lower(), ALERTAS[k], "".join(_bloques(cita[1:], enlace, bloque, nivel, prefijo))))
            else:
                res.append("<blockquote>%s</blockquote>" % "".join(_bloques(cita, enlace, bloque, nivel, prefijo)))
            continue
        if "|" in l and i + 1 < len(ls) and re.match(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-+:?\s*)*\|?\s*$", ls[i + 1]):
            celdas = lambda f: [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", f.strip().strip("|"))]
            cab = celdas(l)
            i += 2
            filas = []
            while i < len(ls) and "|" in ls[i] and ls[i].strip():
                filas.append((celdas(ls[i]) + [""] * len(cab))[:len(cab)])
                i += 1
            res.append('<div class="tabla-md" tabindex="0"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
                "".join('<th scope="col">%s</th>' % lin(c) for c in cab), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % lin(c) for c in f) for f in filas)))
            continue
        m = ITEM.match(l)
        if m:
            base, num, items = len(m.group(1)), m.group(2)[0].isdigit(), []
            while i < len(ls):
                k = ITEM.match(ls[i])
                if k and len(k.group(1)) <= base + 1:
                    if len(k.group(1)) < base:
                        break
                    items.append([k.group(3)])
                elif not ls[i].strip():
                    sig = next((x for x in ls[i + 1:] if x.strip()), "")
                    if not (sig.startswith(" " * (base + 2)) or ITEM.match(sig) and len(sig) - len(sig.lstrip()) >= base):
                        break
                    items[-1].append("")
                elif ls[i].startswith(" " * (base + 2)) or not re.match(r"^\s*(#|>|```)", ls[i]) and items[-1][-1]:
                    items[-1].append(ls[i][base + 2:] if ls[i].startswith(" " * (base + 2)) else ls[i].strip())
                else:
                    break
                i += 1
            h = []
            for it in items:
                k = re.match(r"\[([ xX~])\]\s+(.*)", it[0])
                estado = ""
                if k:
                    est = {" ": ("pend", "Pendiente"), "~": ("sinver", "Sin verificar")}.get(k.group(1), ("hecho", "Hecho"))
                    estado, it[0] = '<span class="marca-est %s"><span class="oculto">%s: </span></span>' % est, k.group(2)
                n = next((j for j, x in enumerate(it) if j and (not x or ITEM.match(x) or x.lstrip().startswith(("```", ">")))), len(it))
                h.append('<li%s>%s%s%s</li>' % (' class="con-est"' if k else "", estado, lin(" ".join(x.strip() for x in it[:n])), "".join(_bloques(it[n:], enlace, bloque, nivel, prefijo))))
            et = "ol" if num else "ul"
            ini = re.match(r"\d+", m.group(2))
            res.append("<%s%s>%s</%s>" % (et, ' start="%s"' % ini.group() if num and ini.group() != "1" else "", "".join(h), et))
            continue
        if re.match(r"^\s*</?(p|div|br|img|picture|source|a|h\d|details|summary|center|sub|sup)\b[^>]*>", l, re.I):
            t = re.sub(r"<[^>]+>", "", l).strip()  # HTML suelto de README: se conserva solo el texto
            if t:
                res.append("<p>%s</p>" % lin(t))
            i += 1
            continue
        par = []
        while i < len(ls) and ls[i].strip() and not re.match(r"^\s*(#{1,6}\s|>|```|~~~)", ls[i]) and not (par and ITEM.match(ls[i])):
            par.append(ls[i].strip())
            i += 1
        if not par:
            par, i = [l.strip()], i + 1
        res.append("<p>%s</p>" % lin(" ".join(par)))
    return res
