#!/usr/bin/env python3
"""Estima volumen de telemetría y sugiere tamaño de partición.

Ejemplo: estimar_telemetria.py --fuentes 500 --intervalo-s 10 --metricas 8 --retencion-dias 365
Es una aproximación para tablas por filas, tomando como base el formato de PostgreSQL.
Mide con datos reales antes de comprar disco.
"""
import argparse
import sys

FILA = 28          # encabezado de fila y puntero
INDICE = 16        # encabezado, puntero y ocupación parcial de página por entrada de índice
LLENADO = 0.9
CANDIDATAS = [("1 hora", 1 / 24), ("6 horas", 0.25), ("1 día", 1), ("1 semana", 7), ("1 mes", 30), ("1 año", 365)]


def tam(b):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if b < 1000 or u == "TB":
            return "%.1f %s" % (b, u)
        b /= 1000


def num(n):
    return f"{n:,.0f}".replace(",", ".")


def positivo(x):
    v = float(x)
    if not v > 0 or v == float("inf"):
        raise argparse.ArgumentTypeError("debe ser mayor que cero")
    return v


def modelo(nombre, filas_s, bytes_fila, bytes_clave, a):
    dia = filas_s * 86400
    b_dia = dia * ((FILA + bytes_fila) / LLENADO + bytes_clave + INDICE)
    total = b_dia * a.retencion_dias
    limite = a.ram_gb * 1e9 * 0.25
    # La mayor partición cuyos índices y datos activos quepan en 25 % de la RAM, sin exceder un
    # décimo de la retención, para que borrar por partición sea preciso.
    validas = [c for c in CANDIDATAS if b_dia * c[1] <= limite and c[1] <= max(a.retencion_dias / 10, 1 / 24)]
    part = validas[-1] if validas else CANDIDATAS[0]
    n = a.retencion_dias / part[1]
    print("\n%s" % nombre)
    print("  Filas por segundo:      %s (pico x%g: %s)" % (num(filas_s) if filas_s >= 10 else "%.2f" % filas_s, a.pico, num(filas_s * a.pico)))
    print("  Filas por día:          %s" % num(dia))
    print("  Filas retenidas:        %s" % num(dia * a.retencion_dias))
    print("  Espacio por día:        %s" % tam(b_dia))
    print("  Espacio retenido:       %s, sin comprimir ni replicar" % tam(total))
    if total < 5e9 and dia * a.retencion_dias < 5e7:
        print("  Partición:              no hace falta por volumen; basta índice (fuente, tiempo)")
    else:
        print("  Partición sugerida:     %s (~%s particiones)" % (part[0], num(max(n, 1))))
    if not validas:
        print("  AVISO: ni una partición horaria cabe en 25 % de la RAM indicada.")
    if n > 1000:
        print("  AVISO: demasiadas particiones; sube la RAM o reduce la retención del crudo.")
    return filas_s * a.pico, dia * a.retencion_dias


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fuentes", type=positivo, required=True, help="equipos o sensores que envían")
    p.add_argument("--intervalo-s", type=positivo, required=True, help="segundos entre envíos de cada fuente")
    p.add_argument("--metricas", type=positivo, default=1, help="mediciones por envío")
    p.add_argument("--retencion-dias", type=positivo, default=90, help="días que se conserva el crudo")
    p.add_argument("--bytes-metrica", type=positivo, default=8)
    p.add_argument("--ram-gb", type=positivo, default=16, help="memoria del servidor")
    p.add_argument("--pico", type=positivo, default=3, help="factor de ingesta máxima sobre la media")
    a = p.parse_args()
    envios = a.fuentes / a.intervalo_s
    print("Entrada: %s fuentes, un envío cada %g s, %g métricas, %g días" % (num(a.fuentes), a.intervalo_s, a.metricas, a.retencion_dias))
    ancha = modelo("Tabla ancha (una fila por envío)", envios, 16 + a.metricas * a.bytes_metrica, 16, a)
    if a.metricas > 1:
        modelo("Tabla angosta (una fila por medición)", envios * a.metricas, 20 + a.bytes_metrica, 20, a)
    pico, filas = ancha
    print("\nOrientación con tabla ancha:")
    if pico < 100 and filas < 5e7:
        print("  Volumen bajo: tabla normal en cualquier motor relacional.")
    elif pico <= 5000:
        print("  Volumen medio: partición por tiempo, lotes y preagregados.")
    else:
        print("  Volumen alto: extensión especializada o motor columnar, con prueba de carga.")
    horas = a.fuentes * 24 * 365
    print("  Resumen horario: %s filas al año." % num(horas))


if __name__ == "__main__":
    sys.exit(main())
