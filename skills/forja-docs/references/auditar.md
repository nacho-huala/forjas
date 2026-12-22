# Auditar documentación

Mide si alguien puede **confiar** en ella, no si es larga.

1. `python3 $S/revisar_docs.py .` encuentra lo mecánico: enlaces, rutas y comandos que no existen, variables sin documentar, `CLAUDE.md` inflado, memoria sin fecha, credenciales. Confirma cada hallazgo; una ruta de ejemplo no es un error.
2. Lo que un script no ve, lo revisas tú:

| Pregunta | Cómo |
|---|---|
| ¿Es cierto? | Toma cada afirmación de `CLAUDE.md` y `ARCHITECTURE.md` y busca el código que la sostiene |
| ¿Se puede levantar el proyecto? | Sigue el README al pie de la letra en una copia limpia. Anota el primer punto donde falla |
| ¿Falta lo importante? | Compara con los archivos que más cambian y con los flujos principales |
| ¿Se contradice? | Mismo dato en dos documentos: puertos, versiones, nombres, comandos |
| ¿Sobra? | Texto que repite el código, consejos genéricos, planes ya cumplidos |
| ¿Se encuentra? | Desde el README, ¿se llega a todo en dos saltos? |

3. Escribe el plan con `assets/plantillas/auditoria.md` en `audit/docs/YYYY-MM-DD-plan.md`, que no se modifica después, y `audit/docs/ACTIVE_PLAN.md`, que lleva el avance. Ítems `DOC-01`, `DOC-02`…
   - **Alto:** hace daño si alguien le cree (comando que borra, credencial, arquitectura falsa, instalación que no funciona).
   - **Medio:** hace perder tiempo.
   - **Bajo:** orden y estilo.
4. **Detente y muestra el plan.** Luego corrige un ítem a la vez, salvo que pidan todo. Una credencial expuesta se avisa al momento, sin esperar el plan.
5. Estados: `[ ]` pendiente, `[~]` escrito sin verificar, `[x]` comprobado contra el código o corriendo el comando.

Antes de reescribir, corrige. Un documento feo y cierto conserva detalles que uno nuevo pierde. Si hay que rehacerlo, enumera primero los datos que contiene y comprueba que cada uno quedó en alguna parte o se descartó a propósito.
