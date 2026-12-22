# Modo Pulir: auditar y refinar un sistema existente

Se eleva comportamiento, respuesta y ergonomía. La estética se conserva: alguien que mire una captura en reposo no debería notar cambios; alguien que use la app, sí.

## Fase 1: Auditoría

1. **Lee el sistema completo:** componentes, props, variantes, estilos globales y tokens. Ejecuta `auditar_ds.py` con `--ds <carpeta>` si no la detecta sola, y `contraste.py` sobre los tokens.
2. **Inventario.** Lista exacta de componentes, variantes y tokens extraídos del código. Marca duplicados (dos botones, tres tarjetas) y exports que nadie usa.
3. **Evalúa en seis frentes:**

   | Frente | Qué revisar | Apoyo |
   |---|---|---|
   | Tokens | Valores literales, tokens duplicados o huérfanos, paridad claro/oscuro, contraste | Scripts |
   | Componentes | Estados faltantes, API inconsistente, teclado, nombre accesible | Lectura; `audit` de impeccable |
   | Tipografía | Escala real, legibilidad, carga, cifras, textos largos | Auditor; lista de `tipografia.md` |
   | Uso | Formularios, errores, vacíos, navegación, foco en capas, en los 2 o 3 flujos principales | `ux.md` |
   | Comportamiento | Las diez reglas | `reglas-de-oro.md`; skill `transitions-ds` |
   | Plataforma | JS que hoy resuelve el navegador | Modern Web Guidance |

4. **Puntúa cada regla de oro:** Cumple, Parcial, Falta o No aplica, siempre con `archivo:línea`. "Cumple" también necesita evidencia. No fuerces hallazgos: un sistema pequeño puede no necesitar elasticidad en ningún lado.
5. **Prioriza:**
   - **Crítico:** bloquea a alguien (contraste, foco invisible, teclado, área táctil menor a 24 px) o produce errores.
   - **Alto:** se nota en cada uso (feedback de botón, estado de carga).
   - **Medio:** consistencia.
   - **Bajo:** deleite.

   Los tokens de movimiento van primero aunque no se vean, porque los demás cambios dependen de ellos.
6. **Escribe el plan** con `assets/plantilla-polish.md`, y crea o actualiza `DS_POLISH_STATUS.md`. Cada `DSP-xx` debe poder aplicarse y revertirse solo.
7. **Separa las propuestas visuales.** Lo que cambie la apariencia va en su sección, sin ID de ejecución, hasta que el usuario lo apruebe.

Presenta en el chat el diagnóstico en pocas líneas, los tres ítems con mayor impacto y por cuál empezar. Detente.

## Fase 2: Aplicar un ítem

1. Lee el ítem en el plan vivo y abre solo sus archivos.
2. Busca quién usa el componente. Los cambios de API son **aditivos**: props nuevas opcionales, con un valor por defecto que mantenga el comportamiento actual. Si es imposible, detente y explica el impacto.
3. Implementa dentro del `design_system`, para que las pantallas lo hereden sin tocarse.
4. Compara antes y después en reposo. Si cambió algo visible que el ítem no pedía, corrígelo.
5. Verifica como indica SKILL.md, marca el ítem y sugiere el siguiente.

## Casos frecuentes

- **El problema es de flujo, no de componente.** Si falla el orden de los pasos o qué se pide, no lo escondas con pulido: repórtalo aparte, con el cambio propuesto en la app.
- **Hay un tema oscuro a medias.** Mide con `contraste.py` cuánto falta y pregunta: completarlo o quitarlo. Dejarlo así es la peor opción.
- **El sistema es shadcn u otra base casi sin personalizar.** Dilo: el problema probablemente es de identidad, no de pulido. Ofrece Forjar sobre esa base.
- **Dos sistemas conviven.** No los pulas en paralelo. Propón cuál queda como fuente de verdad y qué se migra.
- **La auditoría encuentra gráficos de otra librería.** Es una brecha: ver `graficos.md`.
- **Un componente externo se modificó localmente.** Regístralo antes de actualizar desde su CLI, porque la actualización puede borrar esos cambios.
