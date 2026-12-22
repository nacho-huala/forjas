"""Vuelve a crear descargas/*.skill desde skills/. Uso: python3 herramientas/empaquetar.py [--revisar]

--revisar no escribe: sale con 1 si algún paquete quedó atrás de su carpeta.
"""
import io
import pathlib
import sys
import zipfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
REVISAR = "--revisar" in sys.argv


def archivos(carpeta):
    for f in sorted(carpeta.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and f.name != ".DS_Store":
            yield f.relative_to(carpeta.parent).as_posix(), f.read_bytes()


atrasados = []
for skill in sorted((RAIZ / "skills").iterdir()):
    if not (skill / "SKILL.md").is_file():
        continue
    destino = RAIZ / "descargas" / (skill.name + ".skill")
    actual = dict(archivos(skill))
    previo = {}
    if destino.is_file():
        with zipfile.ZipFile(destino) as z:
            previo = {n: z.read(n) for n in z.namelist()}
    if actual == previo:
        continue
    atrasados.append(skill.name)
    if not REVISAR:
        datos = io.BytesIO()
        with zipfile.ZipFile(datos, "w", zipfile.ZIP_DEFLATED) as z:
            for nombre, contenido in actual.items():
                z.writestr(zipfile.ZipInfo(nombre, (2026, 1, 1, 0, 0, 0)), contenido, zipfile.ZIP_DEFLATED)
        destino.parent.mkdir(exist_ok=True)
        destino.write_bytes(datos.getvalue())

print(("Atrasados: " if REVISAR else "Actualizados: ") + (", ".join(atrasados) or "ninguno"))
sys.exit(1 if REVISAR and atrasados else 0)
