---
name: forja-docs
description: Documentación viva de un proyecto, para agentes y para personas. Úsala al documentar un repo desde cero o uno que ya existe, auditar docs, escribir o mejorar README.md, CLAUDE.md o AGENTS.md, registrar decisiones, hallazgos y pendientes en memory/, al oír "actualiza la memoria", "haz un checkpoint", "¿en qué quedamos?" o "¿qué está pendiente?", y para generar un sitio HTML estático con diagramas de la base de datos por partes (DBML), flujos y estado del proyecto.
---

# forja-docs

Una sola fuente en Markdown, dos lectores. Los agentes leen los `.md`; las personas leen un sitio HTML que se **genera** desde esos mismos `.md`. Nunca se escribe algo solo en el sitio: quedaría desmentido en la siguiente edición.

Los scripts están en `scripts/` de esta skill (Python 3.9+, sin dependencias). Abajo, `$S` es esa ruta.

## Elegir el modo

| Señal | Modo | Lee |
|---|---|---|
| Proyecto nuevo o casi vacío | **Iniciar** | `references/iniciar.md` |
| Repo con código y poca o ninguna documentación | **Documentar lo existente** | `references/documentar-existente.md` |
| Ya hay documentación y se duda de ella | **Auditar** | `references/auditar.md` |
| "actualiza la memoria", "haz un checkpoint", fin de una tarea grande | **Checkpoint** | `references/memoria.md` |
| "¿en qué quedamos?", "¿qué está pendiente?" | **Estado** | abajo; no cargues nada más |
| "que quede documentado siempre", hooks, CI, o terminar el trabajo de otra forja | **Enganche** | `references/enganche.md` |
| Repo mediano o grande, "¿qué se rompe si cambio esto?", graphify | **Mapa del código** (opcional) | `references/mapa-del-codigo.md` |
| README | **README** | `references/readme.md` |
| "hazlo visual", "para el equipo", "web", ver la base o los flujos | **Sitio** | `references/sitio.md`, y según el contenido `references/datos.md` o `references/flujos-y-diagramas.md` |

Si el pedido junta varios, el orden es: documentar o auditar, luego README, luego sitio. Un sitio bonito sobre documentos falsos empeora las cosas.

Pregunta solo lo que el repo no responde. Suele bastar con: quién va a leer (equipo, cliente, público) y si el sitio saldrá del repo. Mira antes el código, `git log` y los documentos.

### Modo Estado
1. Lee **solo** `memory/STATE.md`, la sección Alta de `memory/BACKLOG.md` y los `audit/*/ACTIVE_PLAN.md` que existan.
2. Compara la fecha de `STATE.md` con `git log --since=<fecha> --oneline | head -20`. Si hubo trabajo después, dilo: el estado está atrasado.
3. Responde en 10 líneas o menos: estado, último hito, pendientes críticos y qué harías ahora.

## Estructura

Crea solo lo que tenga contenido. Un archivo vacío con títulos se lee como "aquí no hay nada" y cuesta igual.

```text
/
├── README.md                 # Personas: qué es, cómo se levanta, dónde seguir
├── CLAUDE.md                 # Agentes: menos de 150 líneas. Con otras herramientas, AGENTS.md (ver iniciar.md)
├── docs/
│   ├── BRIEF.md              # Opcional: acuerdo inicial, lo escribe `forja`
│   ├── ARCHITECTURE.md       # Piezas, límites e invariantes, con un diagrama
│   ├── DECISIONS.md          # Decisiones de 3 a 5 líneas
│   ├── flujos/*.md           # Un recorrido por archivo
│   ├── db/*.dbml             # Esquema generado + grupos.dbml escrito a mano
│   ├── diagramas/*.svg       # Opcional: diagramas hechos con diagram-design
│   ├── sitio.json            # Opcional: conexión con el sistema de diseño
│   └── sitio/index.html      # Generado. No se edita
├── memory/
│   ├── STATE.md              # Foto actual
│   ├── DISCOVERIES.md        # Hallazgos y trampas
│   └── BACKLOG.md            # Pendientes y deuda por prioridad
└── audit/docs/               # Solo si se audita
```

Si el repo ya usa otra organización (`docs/adr/`, MkDocs, Docusaurus, un `CHANGELOG`), respétala y complétala; no montes una segunda al lado.

## Reglas

1. **No repitas el código.** Escribe relaciones entre módulos, contratos, invariantes, razones y trampas. Nada de describir funciones o tipos: lo que se deduce leyendo el archivo envejece sin aportar.
2. **Escribe solo lo comprobado.** Cada afirmación sale de un archivo que leíste o de un comando que corriste. Lo que infieres del nombre o de la costumbre va marcado `Sin confirmar:` o se pregunta. Un agente tratará lo escrito como verdad.
3. **El porqué no está en el código.** Si git, los issues o la persona no lo dicen, escribe "motivo no registrado". No inventes la razón de una decisión pasada.
4. **Densidad por capas.** `CLAUDE.md` se carga en cada sesión: bajo 150 líneas. Lo que crece se mueve a `docs/` o a un `CLAUDE.md` de carpeta y deja un puntero de una línea. Importar con `@archivo` ordena pero no ahorra: el importado también se carga.
5. **Fecha y lugar.** Todo registro de `memory/` y `DECISIONS.md` lleva `YYYY-MM-DD` y el archivo o módulo.
6. **Nada se pierde ni se mezcla.** Un problema ajeno a la tarea se anota de inmediato en `BACKLOG.md` (hay que hacer algo) o `DISCOVERIES.md` (hay que saberlo). No se arregla de paso.
7. **Un hecho, un lugar.** Los demás enlazan. Dos copias terminan diciendo cosas distintas.
8. **Sin secretos ni datos personales.** Solo nombres de variables, nunca valores. Tampoco IP internas, clientes ni datos reales de ejemplo. Si aparece una credencial, avisa: borrarla del archivo no la quita de git, hay que cambiarla.
9. **No borres sin permiso.** Documentos ajenos se corrigen o se proponen para archivar. `DECISIONS.md` no se reescribe: una decisión nueva reemplaza a la anterior y la cita.

## Con las otras forjas

- **Esta skill cierra el trabajo de las demás.** Al terminar cualquier cambio, corre `python3 $S/falta_documentar.py .` y haz el checkpoint. `forja`, la skill que dirige proyectos completos, la usa entre fase y fase.
- Si existe `docs/BRIEF.md`, parte de ahí: qué es el proyecto, para quién y con qué tecnologías ya está respondido.

- `audit/ui/`, `audit/db/`, `audit/backend/` y `audit/deploy/` son de `forja-ui-ux`, `forja-db`, `forja-backend` y `forja-deploy`, que también mantiene `docs/DESPLIEGUE.md`. Aquí se enlazan y se muestran en el sitio; no se copian a `BACKLOG.md`.
- El sitio usa el sistema de diseño del proyecto. Si no hay uno, sale con una apariencia neutra; ofrecer `forja-ui-ux` tiene sentido si el sitio será visible para clientes.
- Si `forja-db` ya dejó un diseño, el DBML sale de ahí o de la base, no de memoria.

## Verificar antes de decir que está listo

```bash
python3 $S/falta_documentar.py .              # cambió el código y no su documento
python3 $S/revisar_docs.py .                  # enlaces, rutas, comandos, variables, memoria, credenciales
python3 $S/construir_sitio.py .               # si hay sitio: resuelve cada "Aviso"
```
- Corre los comandos que el README promete, en una copia limpia si se puede. Los que no corriste, dilo.
- Abre el sitio y míralo: claro, oscuro y a 390 px de ancho.
- Entrega: qué se creó, qué quedó `Sin confirmar` y qué no se pudo comprobar.

No hagas commit ni publiques el sitio salvo que te lo pidan.
