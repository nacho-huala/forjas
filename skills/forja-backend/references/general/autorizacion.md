# Autorización

## Tres niveles, los tres
1. **Función:** ¿puede usar este endpoint? (`pedidos:anular`)
2. **Objeto:** ¿puede actuar sobre **este** pedido?
3. **Campo:** ¿puede ver o cambiar **este** dato?

Los fallos graves suelen estar en el segundo: `GET /pedidos/124` con la sesión de otro. Un UUID lo vuelve difícil de adivinar, no lo autoriza.

**La forma más segura es que la consulta no pueda devolver lo ajeno:**
```sql
SELECT … FROM pedidos WHERE id = :id AND organizacion_id = :organizacion_del_usuario
```
Sin filas → 404. Vale también para exportaciones, búsquedas, conteos, archivos, tareas en segundo plano, WebSocket y RAG. La identidad sale de la sesión, nunca de un parámetro.

## Modelos
| Modelo | Conviene |
|---|---|
| **RBAC:** roles que agrupan permisos | Punto de partida |
| **RBAC por organización:** el rol pertenece a la membresía | SaaS con equipos |
| **ABAC:** reglas con atributos (monto, estado, horario) | Excepciones al rol |
| **ReBAC:** según relaciones (dueño, compartido, carpeta padre) | Documentos compartidos, jerarquías |

### RBAC bien hecho
```
usuarios ─< membresias >─ organizaciones
              └─ rol_id → roles ─< rol_permisos >─ permisos ("pedidos:anular")
```
- **El código pregunta por permisos, no por roles:** `puede("pedidos:anular")`, no `rol == "admin"`. Cambiar qué hace un rol no toca código.
- Permisos en código o migraciones; asignaciones, en datos.
- Nadie otorga más de lo que tiene, y siempre queda un administrador.
- El superadministrador de tu empresa es otra cosa: cuenta separada, segundo factor, registro, y acceso a datos de clientes con motivo y plazo.
- Cachea permisos por poco tiempo e invalida al cambiar.

Evita que los roles se multipliquen (`editor_sin_pagos_zona_norte`): es la señal para agregar una regla por atributo.

## Dónde vive
- **Denegar por defecto:** protección global y excepciones declaradas (`@Publico`). Una prueba recorre las rutas registradas y falla si alguna no declara permiso.
- Función, en el borde. **Objeto, en el servicio**: ahí pasan también las tareas y los scripts.
- La interfaz oculta botones por comodidad; el servidor decide.
- Refuerzo: seguridad por filas en la base (`forja-db`), con la organización fijada por transacción.

Librerías, cuando la regla propia se complica: Casbin (ambos lenguajes), CASL (JavaScript), django-guardian, OpenFGA o SpiceDB (relaciones, como servicio). Para RBAC simple, tres tablas y una función bastan.

## Multiinquilino
Cada consulta, clave de caché, nombre de archivo, mensaje de cola e índice de búsqueda lleva la organización. Cambiar de organización comprueba la membresía. Los trabajos la reciben como dato y la vuelven a comprobar.

## Pruebas mínimas
Para cada recurso: sin sesión, sin permiso, **mismo rol de otra organización**, objeto ajeno, campo restringido, y usuario cuyo rol acaba de cambiar. Genera la matriz en una tabla parametrizada.
