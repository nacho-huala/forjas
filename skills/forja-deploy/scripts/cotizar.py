#!/usr/bin/env python3
"""Cotiza opciones de despliegue en USD y CLP a partir de assets/precios.json.

Uso:
  cotizar.py --listar [TEXTO]          muestra servicios y qué uso cobra cada uno
  cotizar.py escenarios.json           cotiza (Markdown a la salida estándar)
     --dolar 1019.27   fija el dólar; sin esto, consulta mindicador.cl
     --euro 1190       fija el euro (solo si hay ítems en EUR)
     --json ARCHIVO    guarda también el resultado como datos

Formato de escenarios.json: ver references/cotizar.md. Un valor de uso puede ser un número o
[normal, alto]. No inventa precios: un ítem fuera de la lista exige "fuente".
"""
import argparse
import datetime
import json
import sys
import urllib.request
from pathlib import Path

PRECIOS = Path(__file__).resolve().parent.parent / "assets" / "precios.json"
IVA = 0.19
API = "https://mindicador.cl/api/"


def salir(m):
    sys.exit("Error: " + m)


def indicador(nombre, api):
    with urllib.request.urlopen(urllib.request.Request(api + nombre, headers={"User-Agent": "forja-deploy"}), timeout=8) as r:
        s = json.load(r)["serie"][0]
    return float(s["valor"]), s["fecha"][:10]


def miles(n, dec=0):
    return f"{n:,.{dec}f}".replace(",", "·").replace(".", ",").replace("·", ".")


def usd(n):
    return "US$" + miles(n, 2)


def clp(n):
    return "$" + miles(round(n / 10) * 10)


def par(v, donde):
    v = v if isinstance(v, list) else [v, v]
    if len(v) != 2 or not all(isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 for x in v) or v[1] < v[0]:
        salir(f"{donde}: usa un número o [normal, alto], sin negativos y con alto mayor o igual")
    return v


def de_lista(it, p, cambio):
    """Costo mensual [normal, alto] en USD de un servicio de precios.json, y sus avisos."""
    cant = it.get("cantidad", 1)
    uso, tarifas, avisos = it.get("uso", {}), p.get("uso", {}), []
    malos = set(uso) - set(tarifas)
    if malos:
        salir(f'{it["id"]}: no reconoce {", ".join(sorted(malos))}. Usa: {", ".join(tarifas) or "ninguno"}')
    total = [0.0, 0.0]
    for k, v in uso.items():
        for i, x in enumerate(par(v, f'{it["id"]}.{k}')):
            f = tarifas[k]
            if "tope" in f:
                if x > f["tope"]:
                    avisos.append(f'**No cabe{" en el caso alto" if i else ""}:** {k} = {miles(x, 1)} y el tope es {miles(f["tope"], 1)}')
            else:
                total[i] += max(0, x - f["incluido"]) * f["precio"]
    total = [max(0, x - p.get("credito", 0)) for x in total]
    total = [max(p.get("minimo", 0), x + p["fijo"] * cant) for x in total]
    falta = [k for k in tarifas if k not in uso]
    if falta:
        avisos.append("Sin estimar: " + ", ".join(falta))
    if p.get("nota"):
        avisos.append(p["nota"])
    if p.get("moneda") == "EUR":
        total = [x * cambio["eur"] / cambio["usd"] for x in total]
    return total, list(dict.fromkeys(avisos))


def propio(it, cambio):
    """Ítem escrito a mano: monto en usd, eur o clp, u horas por clp_hora."""
    n = it.get("nombre") or salir("un ítem no tiene id ni nombre")
    if "horas" in it:
        v = [x * it["clp_hora"] / cambio["usd"] for x in par(it["horas"], n)]
        return v, ["Trabajo de personas, sin IVA"], False
    m = [k for k in ("usd", "eur", "clp") if k in it]
    if len(m) != 1:
        salir(f"{n}: indica un solo monto en usd, eur o clp")
    if not it.get("fuente"):
        salir(f"{n}: falta la fuente del precio (enlace, o «estimación»)")
    if m[0] == "eur" and not cambio["eur"]:
        salir("falta --euro")
    f = {"usd": 1, "clp": 1 / cambio["usd"], "eur": (cambio["eur"] or 0) / cambio["usd"]}[m[0]]
    cada = it.get("cada", "mes")
    if cada not in ("mes", "anio", "unica"):
        salir(f'{n}: "cada" debe ser mes, anio o unica')
    v = [x * f / (12 if cada == "anio" else 1) for x in par(it[m[0]], n)]
    return v, [("Pago anual, prorrateado. " if cada == "anio" else "") + "Fuente: " + it["fuente"]], it.get("iva", True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("escenarios", nargs="?")
    ap.add_argument("--listar", nargs="?", const="")
    ap.add_argument("--dolar", type=float)
    ap.add_argument("--euro", type=float)
    ap.add_argument("--json")
    ap.add_argument("--api", default=API, help=argparse.SUPPRESS)
    a = ap.parse_args()
    datos = json.loads(PRECIOS.read_text(encoding="utf-8"))
    P = datos["items"]
    if a.listar is not None:
        for k, p in P.items():
            if a.listar.lower() in (k + p["nombre"] + p["capa"]).lower():
                base = f'mínimo US${p["minimo"]}' if "minimo" in p else f'{"€" if p.get("moneda") == "EUR" else "US$"}{p["fijo"]}'
                print(f'{k:24} {base:14} {p["capa"]:9} uso: {", ".join(p.get("uso", {})) or "-"}')
        return
    if not a.escenarios:
        ap.error("falta escenarios.json (o usa --listar)")
    try:
        E = json.loads(Path(a.escenarios).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        salir(f"no pude leer {a.escenarios}: {e}")
    opciones = E.get("opciones") or salir('falta la lista "opciones"')
    avisos = []
    ids = [i.get("id") for o in opciones for i in o["items"]]
    for i in filter(None, ids):
        if i not in P:
            salir(f'"{i}" no está en precios.json. Mira --listar, o escríbelo con nombre, monto y fuente')
    con_eur = any(i in P and P[i].get("moneda") == "EUR" for i in ids) or any("eur" in i for o in opciones for i in o["items"])

    if a.dolar:
        dolar, origen = a.dolar, "indicado a mano"
    else:
        try:
            dolar, f = indicador("dolar", a.api)
            origen = f"dólar observado del {f}, mindicador.cl"
        except Exception:
            r = datos["dolar_referencia"]
            dolar, origen = r["valor"], f'**de referencia, del {r["fecha"]}**'
            avisos.append("No se pudo consultar el dólar de hoy: se usó el de referencia. Repite con `--dolar`.")
    euro = a.euro
    if con_eur and not euro:
        try:
            euro = indicador("euro", a.api)[0]
        except Exception:
            salir("hay precios en euros y no pude consultar su valor: agrega --euro")
    if dolar < 100 or dolar > 10000:
        salir(f"el dólar a {dolar} no parece estar en pesos chilenos")
    cambio = {"usd": dolar, "eur": euro}

    dias = (datetime.date.today() - datetime.date.fromisoformat(datos["verificado"])).days
    if dias > 45:
        avisos.append(f"Los precios se verificaron hace {dias} días. Abre las fuentes y actualiza `precios.json` antes de decidir.")

    recupera = E.get("iva", "costo") == "credito"
    res = []
    for o in opciones:
        filas, unicos = [], []
        for it in o["items"]:
            if it.get("id"):
                p = P[it["id"]]
                v, av = de_lista(it, p, cambio)
                filas.append((p["nombre"] + (f' × {it["cantidad"]}' if it.get("cantidad", 1) != 1 else ""), v, av, True, p["fuente"]))
            else:
                v, av, iva = propio(it, cambio)
                (unicos if it.get("cada") == "unica" else filas).append((it["nombre"], v, av, iva, None))
        neto = [sum(f[1][i] for f in filas) for i in (0, 1)]
        iva = [sum(f[1][i] for f in filas if f[3]) * IVA for i in (0, 1)]
        total = [neto[i] + (0 if recupera else iva[i]) for i in (0, 1)]
        res.append(dict(nombre=o["nombre"], para=o.get("para", ""), filas=filas, unicos=unicos, neto=neto, iva=iva, total=total,
                        cabe=not any("No cabe" in x for f in filas for x in f[2])))

    rango = lambda v, f: f(v[0]) if abs(v[1] - v[0]) < 0.005 else f"{f(v[0])} a {f(v[1])}"
    pesos = lambda v: clp(v * dolar)
    print(f'# Cotización: {E.get("proyecto", "sin nombre")}\n')
    print(f'Fecha: {datetime.date.today()}. Precios verificados el {datos["verificado"]}. Dólar: ${miles(dolar, 2)} ({origen}).')
    print("IVA de 19 % " + ("mostrado aparte: se supone recuperable como crédito fiscal." if recupera else "incluido en el total: se supone que es un costo.") + "\n")
    for x in avisos:
        print(f"> {x}\n")
    print("| Opción | Al mes, CLP | Al mes, USD | Al año, CLP | Cabe |\n|---|---|---|---|---|")
    for r in res:
        print(f'| **{r["nombre"]}** | {rango(r["total"], pesos)} | {rango(r["total"], usd)} | {rango([12 * x for x in r["total"]], pesos)} | {"sí" if r["cabe"] else "**no**"} |')
    print(f'\nSi el dólar sube $50, cada US$10 mensuales cuestan $500 más al mes. El rango va del uso normal al uso alto.')
    for r in res:
        print(f'\n## {r["nombre"]}\n' + (f'\n{r["para"]}\n' if r["para"] else ""))
        print("| Pieza | USD al mes | CLP al mes | Observaciones |\n|---|---|---|---|")
        for n, v, av, _, f in r["filas"]:
            print(f'| {f"[{n}]({f})" if f else n} | {rango(v, usd)} | {rango(v, pesos)} | {" · ".join(av)} |')
        print(f'| Neto | {rango(r["neto"], usd)} | {rango(r["neto"], pesos)} | |')
        print(f'| IVA 19 % | {rango(r["iva"], usd)} | {rango(r["iva"], pesos)} | {"Recuperable, no sumado" if recupera else ""} |')
        print(f'| **Total** | **{rango(r["total"], usd)}** | **{rango(r["total"], pesos)}** | |')
        for n, v, av, iva, _ in r["unicos"]:
            v = [x * (1 + (IVA if iva and not recupera else 0)) for x in v]
            print(f'\nPago único: {n}, {rango(v, pesos)} ({rango(v, usd)}). {" ".join(av)}')
    if a.json:
        Path(a.json).write_text(json.dumps({"dolar": dolar, "fecha": str(datetime.date.today()), "opciones": [
            {k: r[k] for k in ("nombre", "neto", "iva", "total", "cabe")} for r in res]}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
