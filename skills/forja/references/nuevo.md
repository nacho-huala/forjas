# Proyecto nuevo

Contenido: 0 Acuerdo · 1 Cimientos · 2 Datos · 3 Servicio · 4 Interfaz · 5 Primer recorrido · 6 Los demás · 7 Salida

Antes de empezar, dimensiona:

| Tamaño | Señales | Recorrido |
|---|---|---|
| Prueba o herramienta personal | Un usuario, pocas pantallas | 0 breve → 5 → cierre. Un solo hilo |
| Producto pequeño | Un equipo, menos de 10 pantallas | 0 → 1 → 2 y 3 juntas → 4 → 5 → 6 |
| Producto que crecerá | Clientes, datos sensibles, varias personas | Todas |

Muestra el recorrido que propones y las fases que saltas. Una frase basta.

## 0. Acuerdo
Una sola entrevista, en una tanda de hasta ocho preguntas. Deduce lo que ya dijo.

1. Qué problema resuelve, quién lo usa y en qué situación.
2. **Los 3 a 5 recorridos** que deben funcionar para que sirva. Es la pregunta más importante: de ahí sale todo.
3. Qué queda fuera de la primera versión.
4. Tecnologías ya decididas o que el equipo domina: lenguaje, base de datos, hosting.
5. Quién entra y con qué: cuentas propias, Google, SSO, sin cuentas.
6. Datos: cuántos, si hay sensores o alta frecuencia, si hay dinero, salud o datos personales.
7. Temas claro, oscuro o ambos, y referencias visuales: imágenes, webs, estilos, y qué evitar.
8. Plazo, y si es personal, comercial o para un cliente.

Las preguntas finas (retención, roles, colas, densidad) las hará cada forja cuando toque. No las adelantes.

Escribe `docs/BRIEF.md` y `audit/forja/ACTIVE_PLAN.md` con las plantillas. **Pausa:** muestra ambos en corto y espera el visto bueno.

## 1. Cimientos — `forja-docs`, modo Iniciar
Repo, `README.md`, `CLAUDE.md`, primeras decisiones, `memory/STATE.md`. Agrega a `CLAUDE.md` la regla de cierre que trae `forja-docs` en su `references/enganche.md` y ofrece, sin insistir, el aviso automático.

Luego un esquema de cada recorrido en `docs/flujos/`: pasos y qué puede fallar, marcado "Planeado, sin construir". Son el contrato de las tres fases que siguen.

## 2. Datos — `forja-db`, modo Crear
Desde los recorridos, no desde una lista de tablas. Solo lo que usa la primera versión. **Pausa de la forja:** motor y modelo.

## 3. Servicio — `forja-backend`, modo Crear
Arquitectura, autenticación, y el contrato de los endpoints del primer recorrido. **Pausa de la forja.** Deja andando salud, configuración, errores, sesión y pruebas. El resto de los endpoints espera.

## 4. Interfaz — `forja-ui-ux`, modo Forjar
Dirección visual, tokens, y solo los componentes del primer recorrido. **Pausa de la forja:** dirección visual.

Puede ir antes o en paralelo a 2 y 3: no depende de ellas hasta conectar datos. Conviene adelantarla si el proyecto se juega en lo visual, o si hay que mostrar algo pronto.

Si no hay interfaz, sáltala. Si es una landing sin datos, salta 2 y 3.

## 5. Primer recorrido completo
El más importante, de la pantalla a la base y de vuelta, con datos reales de prueba. Incluye error, vacío y sin permiso. Es la primera vez que las tres capas se encuentran: lo que no calza se corrige en la forja que corresponde.

**Pausa:** muéstralo funcionando. Aquí es donde el usuario descubre lo que de verdad quería. Actualiza el brief si cambió.

## 6. Los demás recorridos
Uno por ítem, con el modo **Cambio** (`cambio.md`). El orden lo da el valor, no la facilidad.

## 7. Salida — `forja-deploy`
El modo Evaluar conviene **antes**, junto con la fase 3: dónde va a correr cambia el motor, las tareas en segundo plano y el costo. Para una prueba personal basta su versión corta. Aquí se prepara y se ejecuta.

Solo si va a producción o la usará otra gente:
- `forja-backend` y `forja-db`, modo Auditar: seguridad, respaldos **restaurados de prueba**, límites.
- `forja-ui-ux`: revisión de uso en los recorridos, accesibilidad y rendimiento.
- `forja-docs`: README probado en una copia limpia y sitio, si el equipo lo quiere.
- Con dinero, salud o muchos datos personales, recomienda una revisión de seguridad independiente.

- `forja-deploy`, modo Desplegar: ensayo, salida y vuelta atrás probada.

Desplegar lo decide y aprueba el usuario.
