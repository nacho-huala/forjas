# Auditoría de Base de Datos - [YYYY-MM-DD HH:MM]

## Contexto Analizado
- **Motor, versión, edición, alojamiento:** [...] · **Soporte hasta:** [...]
- **Alcance:** [esquemas, tablas, módulos]
- **Evidencia disponible:** [solo código / diagnóstico del AAAA-MM-DD / conexión de lectura]
- **Estadísticas acumuladas desde:** [fecha]
- **Qué duele hoy:** [...]

## Resumen
[Tres o cuatro frases]

## Matriz de Priorización
| ID | Frente | Ubicación (`archivo:línea` u objeto) | Problema | Solución (nivel) | Impacto | Riesgo | Certeza | Estado |
|----|--------|--------------------------------------|----------|------------------|---------|--------|---------|--------|
| DB-01 | | | | (N1) | Crítico | Bajo | Medido | [ ] Pendiente |

Certeza: Medido · Visible en el código · Hipótesis. Estado: `[ ]` Pendiente · `[~]` Sin verificar · `[x]` Completado.

## Fichas Técnicas

### [DB-01] Título
- **Actual:** [código, SQL o definición]
- **Evidencia:** [plan, estadística, volumen]
- **Propuesto:** [código, SQL o migración exacta]
- **Bloqueo y duración esperados:** [...]
- **Cómo comprobarlo:** [comando y resultado esperado]
- **Reversión:** [...]

## Lo que está bien
- [Decisiones correctas que conviene no cambiar]

## No verificado
- [Qué falta y qué comando o acceso lo resolvería]

## Fuera de alcance
- [Hallazgos del backend o infraestructura, una línea cada uno]

---
Formato de `benchmarks/DB-XX_benchmark.md`:

| | Antes | Después |
|---|---|---|
| Fecha, entorno, filas | | |
| Tiempo (mediana de N ejecuciones) | | |
| Lecturas de página | | |
| Plan (resumen) | | |
| Costo en escritura y espacio | | |
