# Adoptar un repo existente

El sistema ya funciona para alguien. Entender primero, ordenar después, y nunca todo a la vez.

1. **Foto — `forja-docs`, modo Documentar lo existente.** Inventario, arquitectura, 2 o 3 recorridos reales, `CLAUDE.md`, memoria. Nada de cambios de código. Deja `docs/BRIEF.md` con lo que el proyecto **es** hoy, y marca `Sin confirmar` lo deducido. Si el repo pasa de unos 150 archivos de código, ofrece aquí, una sola vez, el mapa con graphify (`references/mapa-del-codigo.md` de `forja-docs`).
2. **Preguntas, una tanda:** qué duele hoy, qué no se puede tocar, qué viene pronto, y si hay entorno de pruebas.
3. **Decidir qué auditar.** Por defecto, solo lo que duele o lo que se va a construir encima. Las tres auditorías juntas producen sesenta ítems y ninguna mejora. Si no hay dolor claro, este orden:
   1. Lo que puede hacer daño: credenciales, permisos, respaldos (`forja-backend`, `forja-db`).
   2. Lo que frena: consultas lentas, módulos que todos temen tocar.
   3. Lo que se ve: `forja-ui-ux`, Pulir y después Migrar.
4. **Una auditoría por conversación**, en solo lectura, con la forja que corresponda. Cada una deja su plan en `audit/<área>/`.
5. **Un solo orden.** Con los planes listos, arma `audit/forja/ACTIVE_PLAN.md`: junta los ítems altos de todas las áreas, ordénalos por daño y luego por costo, y agrupa los que tocan los mismos archivos. Si dos se contradicen, resuélvelo con el usuario. **Pausa.**
6. **Ejecutar de a uno**, con el cierre completo en cada ítem.

Lo que encuentres y no entre queda en `memory/BACKLOG.md`. Un repo adoptado no tiene que quedar perfecto: tiene que quedar entendible, seguro y mejor que ayer.

Si ya tenía su propia organización de documentos o decisiones, se respeta. No conviertas todo al formato de las forjas por uniformidad.
