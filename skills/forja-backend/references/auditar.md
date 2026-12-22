# Modo Auditar

## Fase 1: auditoría y plan

1. **Contexto.** `entrevista.md` sin repetir lo que está en el código. Versiones y su soporte.
2. **Mapa.** Lista **todas** las rutas con método, autenticación, permiso, límite y efectos. En sistemas grandes, primero las que escriben, manejan dinero o datos personales, y las públicas. Este inventario encuentra más que cualquier escáner.
3. **Mide.** `auditar_backend.py` sobre el código. Con permiso y en local, `probar_api.py`. Análisis de dependencias (`pip-audit`, `npm audit`), y lee si la vulnerabilidad es alcanzable.
4. **Confirma** cada pista en el archivo. Descarta falsos positivos y anota por qué.
5. **Revisa por frentes:**

   | Frente | Pregunta central | Guía |
   |---|---|---|
   | Autorización | ¿Puedo ver el pedido de otro cambiando el ID? | `autorizacion.md` |
   | Autenticación | ¿Cómo se roba o se revoca una sesión? | `autenticacion.md` |
   | Entrada y salida | ¿Qué pasa con campos de más, enormes o ausentes? ¿Qué se devuelve de sobra? | `endpoints.md` |
   | Abuso | ¿Qué cuesta mil solicitudes por segundo a la ruta más cara? | `proteccion.md` |
   | Fiabilidad | ¿Qué ocurre si se repite, o si el proceso muere justo aquí? | `asincronia.md`, `datos.md` |
   | Dependencias externas | ¿Y si tarda 60 segundos? | `proteccion.md` |
   | Datos | N+1, transacciones, migraciones | `datos.md` |
   | IA | ¿Quién puede escribir lo que el modelo lee? | `rag.md` |
   | Estructura | ¿Se puede probar la regla de negocio sin HTTP? | `arquitectura.md` |
   | Operación | ¿Cómo se sabría que falla ahora? | `operacion.md` |

   Usa además "Al auditar" de la guía del framework.

6. **Clasifica:**
   - **Crítico:** acceso a datos ajenos, ejecución de código, secretos expuestos, pérdida de datos.
   - **Alto:** caída probable, abuso barato, sesión que no se puede revocar.
   - **Medio:** riesgo acotado, deuda que frena.
   - **Bajo:** higiene.

   Agrega riesgo del cambio y certeza: *demostrado*, *visible en el código* o *hipótesis*. Demuestra solo en local y con datos propios.
7. **Escribe el plan** con `assets/plantilla-auditoria.md`. Un crítico explotable se avisa **de inmediato**, sin esperar al informe. Incluye lo que está bien.

En el chat: resumen, tres ítems principales, lo no verificado, y por cuál empezar. Detente.

## Fase 2: un ID a la vez

1. Lee el ítem y comprueba que siga vigente.
2. Escribe primero la prueba que demuestra el problema.
3. Corrige con el cambio más pequeño, en el lugar que cubra **todos** los casos iguales. Busca si el patrón se repite.
4. Revisa la compatibilidad: ¿qué clientes, sesiones o mensajes en cola siguen usando lo anterior?
5. Verifica como indica SKILL.md, actualiza el plan y entrega: cambio, despliegue, comprobación, reversión, siguiente ID.
