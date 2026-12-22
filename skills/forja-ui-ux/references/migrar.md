# Modo Migrar: llevar pantallas antiguas al sistema

Se reemplazan HTML nativo, estilos sueltos y componentes duplicados por los del `design_system`. La lógica, los datos y el comportamiento SSR quedan iguales.

## Fase 1: Auditoría y plan

1. **Mapea el sistema:** exports, props, variantes y tokens reales. Es el único vocabulario permitido en el plan.
2. **Escanea la app** con `auditar_ds.py`; agrupa los hallazgos por módulo. Busca además componentes locales que dupliquen uno del sistema.
3. **Detecta brechas.** Cada patrón sin equivalente va a *Brechas del Design System*, con los `UI-xx` que bloquea. Esos módulos no se migran hasta cerrar la brecha.
4. **Ordena de menor a mayor complejidad:**

   | Complejidad | Señales |
   |---|---|
   | Baja | 1–3 archivos, sin formularios, reemplazos directos |
   | Media | Formularios controlados, modales, estados de carga |
   | Alta | React Hook Form con Zod, tablas con orden o edición, frontera Server/Client delicada, brechas |

   Empezar por lo simple valida el sistema con poco riesgo. Si un módulo de complejidad baja revela un defecto del sistema, corrígelo antes de seguir.
5. Escribe el plan con `assets/plantilla-migracion.md` y sincroniza `ACTIVE_PLAN.md`. Presenta un resumen y detente.

## Fase 2: Un módulo a la vez

1. Lee `ACTIVE_PLAN.md` y abre solo los archivos del ID pedido. Comprueba que no tenga brechas abiertas.
2. Captura el estado actual, si hay navegador, para comparar.
3. Refactoriza en este orden: contenedores y tipografía → controles y acciones → tablas, modales, alertas, estados de carga y vacío.
4. Limpia imports y borra `.css`/`.module.css` del módulo solo tras buscar que nadie más los importe.
5. Verifica como indica SKILL.md y actualiza el plan vivo.

## Trampas

- **React Hook Form:** `register` entrega `ref`, `name`, `onChange` y `onBlur`. Si el componente no reenvía `ref` o su `onChange` entrega un valor en vez de un evento (habitual en Select, Checkbox y DatePicker), usa `Controller`. No cambies el esquema.
- **`<button>` sin `type`** dentro de un `<form>` envía el formulario. Comprueba qué valor por defecto usa el `Button` del sistema para no cambiar ese comportamiento.
- **Select nativo a personalizado:** cambia el envío de `FormData`, el autocompletado y la experiencia móvil. Con Server Actions, confirma que siga enviando su `name`.
- **Diálogos:** el foco debe volver al disparador, y Escape seguir funcionando.
- **Funciones como props** no cruzan de Server a Client Component. Crea un Client Component pequeño que reciba datos serializables.
- **Estilos inline dinámicos** (ancho de una barra de progreso) son legítimos. Pásalos como variable CSS: `style={{ "--progress": value }}`.
- **Selectores de test:** conserva `id`, `data-testid`, `aria-*` y textos que usen los tests.
