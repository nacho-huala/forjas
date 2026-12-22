# Auditoría de Migración UI/UX - [YYYY-MM-DD HH:MM]

## Inventario Detectado en `design_system`
- **Componentes disponibles:** [lista exacta extraída del código]
- **Tokens / variantes clave:** [resumen]

## Brechas del Design System (requieren creación previa)
- [ ] **[Componente]**: requerido por [UI-03, UI-05] para reemplazar [patrón legacy].

## Cola de Migración por Módulos
| ID | Módulo / Ruta | Archivos | Elementos legacy detectados | Complejidad | Bloqueado por | Estado |
|----|---------------|----------|------------------------------|-------------|---------------|--------|
| UI-01 | | | | Baja | — | [ ] Pendiente |

## Detalle por Módulo

### [UI-01] Nombre del módulo
- **Archivos a intervenir:** [rutas]
- **Mapeo de reemplazos:**
  - `<button className="...">` → `<Button variant="...">`
- **No tocar:** [fetch, esquemas, hooks, selectores de test]
- **Riesgos / Next.js:** [frontera Server/Client, refs de formulario]
- **Verificación:** [tipos, build, comparación visual]
