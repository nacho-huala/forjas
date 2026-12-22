"""Imprime el SQL de los modelos SQLAlchemy, con comentarios, sin conectarse a ninguna base.

Uso, desde la carpeta del backend:
    python sql_desde_modelos.py app.db.base:Base > /tmp/esquema.sql
    npx -y @dbml/cli sql2dbml --postgres /tmp/esquema.sql -o ../docs/db/esquema.dbml

El módulo indicado debe importar todos los modelos: los que no se importan no salen.
"""
import importlib
import os
import sys

import sqlalchemy as sa

if len(sys.argv) < 2 or ":" not in sys.argv[1]:
    sys.exit(__doc__)
sys.path.insert(0, os.getcwd())
modulo, nombre = sys.argv[1].split(":")
objeto = getattr(importlib.import_module(modulo), nombre)
dialecto = sys.argv[2] if len(sys.argv) > 2 else "postgresql"


def imprimir(orden, *_, **__):
    sql = str(orden.compile(dialect=motor.dialect)).strip()
    # sql2dbml pierde la zona horaria si va escrita con palabras
    print(sql.replace("TIMESTAMP WITH TIME ZONE", "timestamptz") + ";")


motor = sa.create_mock_engine(dialecto + "://", imprimir)
getattr(objeto, "metadata", objeto).create_all(motor, checkfirst=False)
