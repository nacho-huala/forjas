# Poner en marcha

Solo con la opción elegida y aprobada. Cada paso que crea, paga, publica o cambia DNS espera su propio sí.

Contenido: 0 Antes · 1 Preparar la app · 2 Ensayo · 3 Salida · 4 Vuelta atrás · 5 La primera semana · Recetas por camino

## 0. Antes
Escribe `audit/deploy/ACTIVE_PLAN.md` con tareas `DEP-xx`, cada una con cómo se comprueba. Una por vez.

Pide al usuario que cree las cuentas **a nombre del dueño del proyecto**, con segundo factor y alerta de gasto. No las crees tú ni recibas sus claves.

## 1. Preparar la app
- [ ] **Se construye igual en cualquier parte:** versión de lenguaje fija y archivo de bloqueo en git. Si va en contenedor: imagen en etapas, usuario sin privilegios, `.dockerignore` con `.env`, `.git` y datos.
- [ ] **Configuración por entorno.** Ninguna clave en el código ni en git. `.env.example` con todos los nombres. Si falta una obligatoria, la app no arranca y dice cuál.
- [ ] **Salud:** `/salud` responde rápido. Que no reinicie el proceso si la base está caída un momento: para eso, otra ruta.
- [ ] **Apagado ordenado:** atiende `SIGTERM`, termina lo que está haciendo y cierra conexiones.
- [ ] **Registros a la salida estándar**, sin contraseñas ni datos personales.
- [ ] **Nada en el disco del contenedor**, salvo un volumen declarado.
- [ ] **Migraciones aparte del arranque:** un paso único antes de cambiar de versión. Si cada copia migra al arrancar, compiten.
- [ ] **Detrás de un proxy**, la app confía solo en ese proxy para saber la dirección del cliente y si es HTTPS.

Lo que falte de esta lista es trabajo de `forja-backend`. Regístralo como `DEP-xx` y hazlo con esa skill.

## 2. Ensayo
En un ambiente aparte, con datos inventados:
1. Desplegar la versión actual.
2. Recorrer el flujo principal en la dirección pública, desde un celular con datos móviles.
3. Desplegar otra versión y **volver a la anterior**. Anota cuánto tardó.
4. Sacar un respaldo y **restaurarlo en otra parte**. Cuenta filas y abre la app contra esa copia.
5. Reiniciar todo y comprobar que los datos siguen.

Si el proyecto es personal, bastan 2 y 4.

## 3. Salida
1. Avisa a los usuarios si habrá corte y elige una hora en que alguien pueda quedarse mirando. No un viernes en la tarde.
2. Respaldo justo antes, con su restauración ya ensayada.
3. Migración de base compatible con la versión anterior: agregar primero, quitar en otro despliegue.
4. Desplegar una **versión identificable** (etiqueta o commit), nunca `latest`.
5. **DNS:** baja el TTL a 300 un día antes. Cambia el registro. Conserva lo antiguo encendido unos días.
6. Prueba en la dirección real: entrar, crear, leer, subir un archivo, recibir un correo, y un caso sin permiso.
7. Mira errores y memoria durante una hora.

## 4. Vuelta atrás
Se escribe **antes** de salir, en `docs/DESPLIEGUE.md`: el comando exacto, quién puede hacerlo y qué pasa con los datos creados entremedio. Decide de antemano qué la gatilla: "si no se puede entrar en 10 minutos".

Volver el código es fácil; volver la base, no. Por eso las migraciones destructivas van solas y días después.

## 5. La primera semana
- [ ] Vigilante externo sobre `/salud`, con aviso a una persona que lo lea.
- [ ] Registro de errores.
- [ ] Alerta de gasto, y de disco al 80 % si es un servidor.
- [ ] Al séptimo día, comparar el gasto real con la cotización y corregir `escenarios.json`.
- [ ] Una restauración de prueba agendada cada tres meses.

## Recetas por camino

### Un servidor (SQLite o PostgreSQL propio)
Plantillas en `assets/`: `compose.yml`, `Caddyfile`, `litestream.yml`.
1. Ubuntu LTS. Usuario sin privilegios, acceso SSH solo con llave, actualizaciones de seguridad automáticas.
2. Cortafuegos **del proveedor**: solo 80, 443 y 22, este último limitado si se puede. Docker abre puertos por su cuenta y se salta `ufw`: no publiques el de la base.
3. DNS apuntando al servidor antes de levantar Caddy, para que obtenga el certificado.
4. Desplegar: `VERSION=<commit> docker compose up -d --wait`. Volver: lo mismo con la versión anterior.
5. SQLite: Litestream como servicio del sistema, y una restauración de prueba:
   ```bash
   litestream restore -config /etc/litestream.yml -o /tmp/prueba.db /datos/app.db
   sqlite3 /tmp/prueba.db "PRAGMA integrity_check; SELECT count(*) FROM <tabla>;"
   ```
   La ruta de la base debe ser la misma para la app y para Litestream. Con un volumen de Docker con nombre, monta ese volumen en ambos.
6. PostgreSQL: `pg_dump -Fc` diario, copiado fuera del servidor, con retención y aviso si falla.
7. Hay un corte de segundos en cada despliegue. Si no es aceptable, este camino no es el indicado.

### Next.js con Supabase
1. Proyecto de Supabase en la región más cercana a las funciones. Elige la región de funciones igual a la de la base.
2. Migraciones con su CLI, en git. No a mano en el panel.
3. **RLS activado en cada tabla** y probado con dos usuarios distintos. La clave de servicio, solo en el servidor.
4. Desde funciones, la conexión del pool en modo transacción, sin sentencias preparadas.
5. En Vercel: variables por ambiente, límite de gasto y protección de los despliegues de prueba.
6. Copia propia de la base con `supabase db dump`, y otra de los archivos: el respaldo del plan no los incluye.

### Contenedores administrados (Railway, Render, Fly.io)
1. Un servicio para la API y otro para los trabajos, desde la misma imagen con distinto comando.
2. Base en la misma región y por la red privada.
3. Migración como comando previo al despliegue, no en el arranque.
4. Volumen solo si hace falta, y entonces una sola copia del servicio.
5. Límite de gasto o tamaño máximo definido.
6. Confirma qué respaldo trae la base; si no convence, `pg_dump` programado hacia otro proveedor.

### Despliegue automático
GitHub Actions o la integración del proveedor: pruebas, construir **una vez** la imagen, desplegar a pruebas y, con aprobación manual, la **misma** imagen a producción. Permisos mínimos, credenciales temporales (OIDC) si el proveedor las admite, y acciones de terceros fijadas a un commit.
