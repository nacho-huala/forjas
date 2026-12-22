# Un cambio que cruza capas

Para una funcionalidad nueva o una modificación que toca dos o más capas. También cada recorrido de la fase 6.

## 1. Alcance, en un minuto
Lee `memory/STATE.md`, el flujo que se modifica en `docs/flujos/` y las decisiones relacionadas. Responde:

- Qué podrá hacer la persona que hoy no puede, y cómo se comprueba.
- Qué capas toca:

| Si cambia… | Forja |
|---|---|
| Qué se guarda, cuánto o cómo se consulta | `forja-db` |
| Quién puede, qué entra o sale de la API, algo en segundo plano | `forja-backend` |
| Lo que se ve o se hace en pantalla | `forja-ui-ux` |
| Solo texto, comandos o decisiones | `forja-docs` |

Si resulta ser una sola, derívalo y termina aquí.

Si se toca algo muy usado, averigua antes quién depende de ello: búsqueda de texto y, si está instalado, graphify.

## 2. Contrato primero
Escribe en `docs/flujos/<nombre>.md` los pasos, lo que viaja entre pantalla y API, y qué pasa si falla. Diez líneas. Si el cambio es grande o ambiguo, muéstralo antes de construir; si es claro, avanza.

## 3. Construir en este orden
1. **Datos:** migración compatible con el código actual (agregar antes de quitar).
2. **Servicio:** endpoint con permisos y prueba del caso que debe fallar.
3. **Interfaz:** con componentes del sistema; lo que falte se construye en el sistema.
4. **Conectar** y recorrerlo entero, incluidos error y vacío.
5. **Limpiar** lo que quedó en desuso, en un paso aparte.

Carga cada forja en su turno. En cambios chicos no hace falta la entrevista ni un plan por capa: bastan su guía y su verificación.

## 4. Cerrar
El cierre de `SKILL.md`. El flujo deja de decir "Planeado" solo cuando se recorrió completo.

## Si algo sale mal a la mitad
Un problema de otra capa se resuelve en su forja, no con un parche en la que estás. Si obliga a cambiar una decisión registrada, detente, explícalo y registra la nueva, citando la anterior.
