# Opciones por capa

Precios en `assets/precios.json` y `casos.md`. Aquí, cuándo conviene cada una y qué la descarta.

Contenido: Primero, la forma · Web · API · Trabajos · Base de datos · SQLite · PostgreSQL · Otros motores · Archivos · Caché · Correo, dominio y avisos

## Primero, la forma

| Forma | Qué es | Conviene si | No conviene si |
|---|---|---|---|
| **Estático más servicios** | Sitio en una red de distribución y una base administrada | Poca lógica propia, quieres cero mantención | Hay procesos largos o trabajos |
| **Funciones** (Vercel, Workers) | Código que corre por solicitud | Tráfico irregular, Next.js | Conexiones permanentes, archivos en disco, SQLite, tareas largas |
| **Contenedores administrados** (Railway, Render, Fly) | Tu proceso siempre encendido, sin servidor que cuidar | API en Python o Node con trabajos | Necesitas el costo mínimo y sabes administrar |
| **Un servidor** (VPS) | Una máquina Linux con todo | Presupuesto fijo, alguien la cuida, uso interno | Nadie aplica parches; caerse es grave |
| **Nube grande** (AWS, Azure, Google) | Piezas para todo | La empresa ya está ahí, región en Chile, auditorías | Equipo de una persona sin experiencia |
| **Servidor propio en la empresa** | Un equipo en la oficina | Red interna, datos que no salen, sin acceso desde fuera | Debe verse en internet, o nadie cuida luz, red y respaldo |

Kubernetes solo si ya existe un equipo que lo opera.

## Web

- **Sitio estático o SPA:** Cloudflare, Render estático, Vercel, o el mismo servidor con Caddy. Es la capa más barata: no la compliques.
- **Next.js con render en servidor:** Vercel es lo más directo. También corre como contenedor (`output: "standalone"`) en Railway, Render, Fly o un servidor. Con más de una copia, comparte la caché.
- **Vercel Hobby** no permite pagar excedentes: al pasarse, se detiene. Confirma en sus términos si admite uso comercial antes de ponerlo para un cliente.
- **Streamlit, Dash y paneles en Python:** mantienen conexión abierta. Contenedor o servidor, no funciones.

## API

- Un proceso, un contenedor, escuchando en el puerto que diga el entorno. Sin estado en memoria ni en disco: eso permite reiniciar y duplicar.
- **Dos copias** solo si una caída corta es grave, y después de sacar tareas programadas y sesiones del proceso.
- Con modelos, video o un navegador, mide memoria antes de elegir plan.

## Trabajos en segundo plano y tareas programadas

1. ¿Tarda menos de unos segundos? Quizá no hace falta.
2. **Tabla de trabajos en PostgreSQL** y un proceso aparte. Alcanza para casi todo proyecto chico.
3. **Redis, o Valkey, con Celery o BullMQ:** muchas tareas por minuto, prioridades, reintentos finos.
4. **Programadas:** `cron` del servidor o la tarea programada de la plataforma. No dentro de la API si habrá más de una copia: se ejecutan repetidas.

Un trabajador es otro proceso encendido: cuéntalo en el costo.

## Base de datos: decide así

1. **¿Un solo servidor, pocos escriben a la vez, datos bajo decenas de GB?** SQLite en el servidor es una opción seria, no un juguete.
2. **¿Varios procesos o máquinas escriben, o hay funciones?** PostgreSQL administrado.
3. **¿Además necesitas login, archivos o tiempo real ya hechos?** Supabase.
4. **¿El uso es muy irregular o quieres copias por rama?** Neon.
5. **¿El equipo ya usa SQL Server, MySQL u otro?** Quédate ahí salvo razón fuerte.

## SQLite en el servidor

**Sirve cuando** todo corre en **una** máquina con disco persistente. Lee rápido, no tiene costo ni proceso aparte, y el respaldo es un archivo.

**No sirve en:** funciones sin servidor; contenedores sin volumen, donde se borra en cada despliegue; varias copias de la API; carpetas de red (NFS, SMB), que pueden corromperla.

Reglas al ponerla en producción:
- `journal_mode=WAL`, `busy_timeout=5000`, `foreign_keys=ON`. Transacciones de escritura cortas: escribe uno a la vez.
- El archivo vive en el volumen, junto a sus `-wal` y `-shm`, **fuera** de la carpeta del código y de la carpeta pública.
- **Nunca respaldes con `cp`** mientras está en uso. Usa `sqlite3 app.db "VACUUM INTO 'copia.db'"` o **Litestream**, que copia los cambios de forma continua a R2 o S3 (`assets/litestream.yml`).
- Litestream es una copia asíncrona: una caída puede perder los últimos segundos. Restaura con `litestream restore`, y ensáyalo.
- Un solo proceso de Litestream por base, y no dos servidores replicando al mismo destino.
- Desplegar con volumen implica un corte de segundos: no puede haber dos versiones usando el disco a la vez.

**SQLite administrado:** Turso o Cloudflare D1. Conservan el SQL, quitan el límite de una máquina y agregan red de por medio. No son un cambio transparente: usan su propio cliente.

**Señales para pasar a PostgreSQL:** errores `database is locked` con el tiempo de espera ya puesto; hace falta una segunda máquina; alguien necesita permisos distintos por usuario de base; analítica pesada junto a la operación.

## PostgreSQL

| Opción | Conviene si | Ojo con |
|---|---|---|
| **Supabase** | Quieres login, archivos y API junto a la base | Gratis se pausa tras una semana y no respalda. Activa RLS en toda tabla expuesta. Los respaldos de la base no incluyen los archivos. Desde funciones, conecta por el pool |
| **Neon** | Uso irregular, copias por rama | Gratis se duerme a los 5 minutos y la primera consulta espera. Encendida todo el mes, compara con una de precio fijo |
| **Railway, Render, Fly** | La API ya vive ahí: misma red, una cuenta | Mira qué respaldo trae el plan. En Railway es un contenedor con volumen: el respaldo lo decides tú |
| **Lightsail, RDS, Cloud SQL, Azure** | Ya hay nube, o se exige región | El valor de lista no incluye disco extra, respaldo ni alta disponibilidad |
| **Propio en el servidor** | Costo mínimo y alguien que lo cuide | Tú haces respaldo, parches y monitoreo. No publiques el puerto 5432 |

**Extensiones:** si usas TimescaleDB, PostGIS o pgvector, confirma que el proveedor la ofrezca **en la versión mayor que usarás**, y con qué licencia. TimescaleDB es la que más sorprende. Si no está, sirve el particionado nativo, un servidor propio o el servicio de sus creadores.

**Conexiones:** cada copia de la API abre las suyas. Copias × tamaño del pool debe quedar bajo el máximo del plan.

## Otros motores

- **SQL Server:** Azure SQL administrado, o servidor propio con licencia. Express es gratis con límites de tamaño, memoria y CPU. La licencia suele costar más que la máquina: cotízala aparte.
- **MySQL o MariaDB:** administrado en casi toda nube, o en el servidor.
- **MongoDB:** Atlas.
- **ClickHouse o series de tiempo grandes:** calcula volumen con `forja-db` antes.

## Archivos

- **Nunca en el disco del contenedor.** Almacenamiento de objetos: Cloudflare R2 no cobra la salida; Supabase Storage si ya estás ahí; S3 en AWS.
- Sube directo desde el navegador con una dirección firmada, para no pasar el archivo por la API.
- En un servidor único, una carpeta en el volumen es aceptable si entra en el respaldo.

## Caché

Empieza sin ella. Primero índices y encabezados HTTP. Si hace falta y hay una sola copia, memoria del proceso. Redis cuando varias copias comparten sesiones, límites o cola.

## Correo, dominio y avisos

- **Correo:** un servicio de envío con SPF, DKIM y DMARC en el dominio. No desde el propio servidor: cae en spam.
- **Dominio:** `.cl` en NIC Chile (nic.cl). Confirma el precio ahí. Que quede a nombre del dueño del negocio, no de quien programa.
- **HTTPS:** automático en las plataformas y con Caddy.
- **Avisos mínimos:** un vigilante externo que consulte `/salud` cada minuto, un registro de errores, alerta de gasto en el proveedor, y alerta de disco si es un servidor.
