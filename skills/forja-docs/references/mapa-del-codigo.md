# Mapa del código con graphify (opcional)

[graphify](https://github.com/Graphify-Labs/graphify) convierte el código en un grafo que se consulta: quién importa qué, qué llama a qué, dónde hay ciclos. Ahorra lecturas en repos medianos y grandes. Las forjas funcionan igual sin él.

## Cuándo ofrecerlo
- El repo ya existe y tiene unos 150 archivos de código o más, o varias personas trabajaron en él sin documentarlo.
- Se va a mover, partir o borrar algo muy usado.

No lo ofrezcas en proyectos nuevos o chicos: `inventario.py` y una búsqueda bastan. Si ya está instalado (`graphify --version`), úsalo sin preguntar; si no, propónlo en una línea y espera un sí. Si no lo quieren, sigue sin él.

## Instalar y construir
Es el paquete `graphifyy`, con doble y. Necesita Python 3.10 o superior.
```bash
uv tool install graphifyy          # o: pipx install graphifyy
```
**Solo el programa.** No corras `graphify install`, `graphify claude install` ni `graphify hook install` por tu cuenta: agregan skills, editan `CLAUDE.md` o instalan enganches. Son decisión del usuario.

Guarda el grafo fuera del repo, así no hay nada que ignorar ni subir por error:
```bash
export GRAPHIFY_OUT="$HOME/.cache/graphify/<proyecto>"          # Linux, macOS, Git Bash
$env:GRAPHIFY_OUT = "$env:LOCALAPPDATA\graphify\<proyecto>"     # PowerShell
graphify update .
```
La variable tiene que estar definida en **cada** terminal donde se consulte. `update` analiza el código en el equipo, sin modelo ni claves. El comando `/graphify` de su skill es otra cosa: envía documentos, PDF e imágenes a un modelo. No lo uses sin avisar qué se enviaría.

Si el equipo prefiere `graphify-out/` dentro del repo, agrégala a `.gitignore`: pesa varios MB.

## Preguntar
| Quieres saber | Comando |
|---|---|
| Qué piezas sostienen todo | `graphify god-nodes --top 15` |
| Ciclos entre archivos | `graphify cycles` |
| Qué archivos usan este | `graphify importers ruta/archivo.tsx` |
| Quién llama a esta función | `graphify callers archivo.py:funcion` |
| Qué se afecta si la cambio | `graphify affected funcion --depth 4` |
| Camino entre dos funciones | `graphify chain desde hasta` |
| Qué contiene un archivo | `graphify outline ruta/archivo.py` |

Empieza por `god-nodes` y `cycles`. De `GRAPH_REPORT.md` lee las secciones que necesites, no entero: en repos grandes tiene decenas de miles de palabras. Si un nombre es ambiguo, usa `archivo:nombre`. Para componentes de React, `importers` es más fiable que `affected`.

## Qué no ve
El grafo sigue imports y llamadas escritas directamente. **No** encuentra:

- Dependencias de FastAPI: con `Depends(usuario_actual)`, `callers usuario_actual` no lista los endpoints.
- Tareas y eventos por nombre: `send_task("avisos.enviar")`, colas, webhooks.
- La pantalla llamando a la API: `fetch("/ordenes")` no queda unido a su ruta.
- El SQL escrito como texto, y las tablas que toca.
- `getattr`, registros de plugins, inyección por configuración.
- Archivos que solo reexportan. La construcción avisa: "yielded no symbols".

En esos casos responde vacío, y puede agregar "rg agrees" igual. Por eso:

- **Vacío no significa que no se use.** Antes de borrar algo o decir que un endpoint no tiene protección, busca el nombre como texto en todo el repo, la ruta y el nombre de la tarea, y léelo.
- Los permisos, las colas, la base y el paso de pantalla a API se siguen leyendo, no con el grafo.
- Lo marcado `INFERRED` es una deducción. En los documentos va `Sin confirmar:` hasta verlo en el código.

## Cómo entra en el trabajo
1. **Documentar lo existente:** después de `inventario.py`, elige qué leer con las piezas centrales y los ciclos. Los recorridos se siguen leyendo archivo por archivo.
2. **Antes de un cambio:** `importers` o `affected` más una búsqueda de texto dan la lista de lo que hay que revisar.
3. **Después de cambiar código:** `graphify update .` de nuevo. Un grafo viejo miente con seguridad.

El grafo no es documentación: se regenera y nadie lo mantiene. Lo que aprendas de él y siga importando va a `docs/ARCHITECTURE.md` o `memory/DISCOVERIES.md`.

*Probado con graphifyy 0.9.132 en diciembre de 2026. Cambia seguido: confirma con `graphify --help`.*
