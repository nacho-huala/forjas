# Diseño de Base de Datos - [YYYY-MM-DD HH:MM]

## Requisitos
- **Producto y usuarios:** [...]
- **Tipos de datos:** [transaccional / telemetría / analítica / documentos / geo / vectores]
- **Volumen:** [hoy, dos años] · **Concurrencia:** [...]
- **Telemetría:** [fuentes, intervalo, métricas, atrasos; salida de la calculadora] o [no aplica]
- **RPO / RTO:** [...] · **Datos sensibles y normas:** [...]
- **Supuestos sin confirmar:** [...]

## Motor
| | Elección | Alternativa | Qué haría cambiar la decisión |
|---|---|---|---|
| Motor, versión, edición | | | |
| Alojamiento y extensiones | | | |

## Accesos principales
| # | Operación | Filtro y orden | Frecuencia | Latencia | Resuelto por |
|---|-----------|----------------|------------|----------|--------------|

## Modelo
[Diagrama ER en Mermaid]

| Decisión | Elegido | Alternativa y por qué no |
|----------|---------|--------------------------|

## Diseño físico
- **Tablas:** [propósito, clave, filas esperadas]
- **Índices:** [cada uno con la operación que lo justifica]
- **Partición, compresión, agregados, retención:** [...]

## Seguridad y operación
- **Roles:** [...] · **Aislamiento entre clientes:** [...]
- **Respaldo y prueba de restauración:** [...]
- **Monitoreo y alertas:** [...]
- **Pool de conexiones:** [cálculo]

## Verificación
- [ ] Migraciones desde cero, mismo motor y versión
- [ ] Planes con volumen creíble
- [ ] Restricciones rechazan datos inválidos
- [ ] Ingesta al ritmo máximo, si hay telemetría
- [ ] Restauración probada

## Señales para revisar el diseño
- [...]
