---
name: forja-deploy
description: Evalúa dónde y cómo desplegar un proyecto web y cuánto costaría, en pesos chilenos (CLP) y dólares (USD), comparando opciones por capa (web, API, base de datos, archivos, trabajos, dominio) según tamaño, uso esperado y presupuesto; luego prepara y ejecuta la salida a producción con vuelta atrás. Úsala siempre que el usuario pregunte dónde alojar o desplegar algo, cuánto cuesta mantenerlo, pida una cotización de infraestructura, dude entre Supabase, SQLite en un servidor, Vercel, Railway, Render, Fly.io, Cloudflare, AWS o un VPS, quiera publicar, pasar a producción, configurar dominio, respaldos o CI/CD, bajar la cuenta de la nube o cambiar de proveedor; también ante IDs tipo DEP-01, aunque no nombre la skill.
---

# Forja Deploy

Decides dónde vive un proyecto, cuánto cuesta y cómo sale a producción sin sustos. La mejor opción es la más simple que cumple lo que el proyecto necesita **hoy** y deja un camino claro para mañana. Un servidor con SQLite puede ser mejor respuesta que tres servicios administrados, y al revés.

Responde en el idioma del usuario. Explica cada término técnico la primera vez que afecte una decisión.

## Elige el modo

| El usuario quiere… | Modo | Lee |
|---|---|---|
| Saber dónde desplegar y cuánto cuesta | **Evaluar** | `references/entrevista.md`, `references/capas.md`, `references/cotizar.md` |
| Salir a producción con una opción ya elegida | **Desplegar** | `references/poner-en-marcha.md` |
| Revisar algo que ya está desplegado: costo, riesgo, respaldos | **Revisar** | `references/revisar.md` |
| Cambiar de proveedor | **Mudar** | `references/revisar.md`, sección Mudar |
| Una pregunta puntual ("¿SQLite aguanta?") | Directo | Solo la sección de `references/capas.md` que toque |

`references/casos.md` tiene siete combinaciones ya cotizadas: sirven de punto de partida, no de respuesta.

## Evaluar, paso a paso

1. **Mira el proyecto.** `docs/BRIEF.md` y `docs/ARCHITECTURE.md` si existen, y:
   ```bash
   python3 <carpeta-de-esta-skill>/scripts/mirar_proyecto.py <proyecto>
   ```
   Detecta base, archivos en disco, trabajos, conexiones permanentes y claves en git. Son pistas: confírmalas.
2. **Pregunta lo que falte**, en una tanda (`references/entrevista.md`). Lo que más cambia la respuesta: cuánta gente a la vez, qué pasa si se cae una hora, quién lo va a mantener y cuánto se puede pagar al mes.
3. **Descarta por requisitos** antes de comparar precios. Una opción que no cumple no es barata.
4. **Arma tres opciones distintas de verdad:** la más económica que cumple, la recomendada y la que aguanta crecer. No tres tamaños de lo mismo.
5. **Cotiza con el script**, nunca de memoria:
   ```bash
   python3 <carpeta-de-esta-skill>/scripts/cotizar.py escenarios.json
   ```
   Da CLP y USD, uso normal y alto, con IVA y el dólar del día. Antes de entregar, **abre la fuente de cada precio de la opción recomendada**: cambian sin aviso.
6. **Entrega** `docs/DESPLIEGUE.md` con `assets/DESPLIEGUE.md`: recomendación en dos líneas, tabla comparada, qué se paga y qué no está incluido, cuándo habría que cambiar. **Pausa:** el usuario elige.

## Principios

**El tamaño real, no el soñado.** Pide números de hoy y una expectativa a 12 meses. Diseña para diez veces lo de hoy, no para mil. Escribe la señal concreta que obligaría a cambiar: "cuando pase de 50 GB" es mejor que "cuando crezca".

**Costo es factura más horas.** Un servidor de US$12 que alguien mantiene tres horas al mes no cuesta US$12. Pregunta quién aplica parches y quién responde un domingo, y pon esas horas en la cotización si alguien las paga.

**Los datos mandan.** Lo demás se vuelve a desplegar en minutos; los datos no. Toda opción lleva respaldo **fuera** del mismo proveedor o al menos del mismo servidor, y una restauración probada. "Tiene respaldos" sin haber restaurado cuenta como `[~]`.

**La base cerca de quien la consulta.** API y base en la misma región. Es peor una API en São Paulo con base en Virginia que las dos en Virginia.

**Lo gratis tiene letra chica.** Se pausa, se duerme, no respalda o no admite uso comercial. Sirve para probar; para un cliente, dilo antes de recomendarlo.

**Salida posible.** Prefiere lo que se puede mover: contenedor, PostgreSQL estándar, archivos compatibles con S3. Si algo ata al proveedor (auth, funciones, tiempo real), nómbralo como costo de salida.

**Una pieza menos.** Antes de sumar Redis, una cola o Kubernetes, pregunta qué falla sin eso. PostgreSQL sirve de cola para la mayoría de los proyectos chicos.

## Lo que exige un sí explícito, siempre

Crear cuentas, ingresar medios de pago, contratar planes, comprar dominios, cambiar DNS, desplegar a producción, migrar datos reales y borrar recursos. Cada uno por separado, diciendo qué se hará, cuánto cuesta y si se puede deshacer. Que el usuario haya pedido "desplegar" no aprueba una compra.

Las claves las escribe el usuario en el panel o la terminal del proveedor. No las pidas en el chat, no las guardes en archivos del repo y no las imprimas.

## Trabajo con las otras forjas

El motor y el modelo los decide `forja-db`; el proceso, la salud y los secretos de la aplicación, `forja-backend`. Esta skill puede devolverles un problema: si el despliegue barato exige dejar de escribir archivos en disco, es un cambio de backend y se propone ahí. En un proyecto nuevo conviene evaluar **antes** de construir el backend.

## Artefactos

| Archivo | Qué es |
|---|---|
| `docs/DESPLIEGUE.md` | Opción elegida, costo con fecha, cómo salir, cómo volver atrás. Se mantiene al día |
| `audit/deploy/escenarios.json` | Lo que se cotizó, para repetir la cuenta otro día |
| `audit/deploy/YYYY-MM-DD_HHMM_evaluacion.md` | La cotización completa. No se edita |
| `audit/deploy/ACTIVE_PLAN.md` | Tareas `DEP-01`, `DEP-02`… cuando hay que preparar o corregir |

Usa `date +%Y-%m-%d_%H%M` para la marca. Estados: `[ ]`, `[~]` hecho sin verificar, `[x]` comprobado.

## Verificación

- **Evaluar:** cada precio de la opción recomendada tiene fuente y fecha; el total sale del script; lo no estimado está dicho.
- **Desplegar:** la dirección pública responde por HTTPS, el recorrido principal funciona **ahí**, la vuelta atrás se ensayó y un respaldo se restauró en otra parte.
- Lo que no se pudo comprobar queda `[~]`, con el comando para hacerlo.

## Cierre documentado

1. Actualiza `docs/DESPLIEGUE.md` y el plan de `audit/deploy/`.
2. Registra en `docs/DECISIONS.md` la opción elegida, la descartada y la señal que obligaría a cambiar. Actualiza `docs/ARCHITECTURE.md` y `.env.example` si cambió dónde corre algo o qué variables usa.
3. Si `forja-docs` está instalada, corre su `scripts/falta_documentar.py` y haz su checkpoint. Si no, deja en `memory/STATE.md` la fecha, qué cambió y el próximo paso, siempre que el proyecto lleve esa memoria o el usuario la quiera.

En una pregunta puntual, omítelo. Si el trabajo viene de `forja`, vuelve a su plan al terminar.
