# Siete casos ya cotizados

Calculados con `scripts/cotizar.py assets/escenarios-ejemplo.json`: precios del 2026-12-30, dólar observado de $1.019,27 e **IVA incluido**. El rango va de uso normal a alto. No incluyen dominio, horas de trabajo ni correo. Repite la cuenta con los números del proyecto antes de citarlos.

| Opción | Al mes, CLP | Al mes, USD | Al año, CLP |
|---|---|---|---|
| **A. Gratis para probar** | $0 | US$0,00 | $0 |
| **B. Un servidor con SQLite** | $15.770 a $18.640 | US$15,47 a US$18,29 | $189.220 a $223.710 |
| **C. Un servidor con PostgreSQL propio** | $31.760 a $38.410 | US$31,16 a US$37,68 | $381.130 a $460.890 |
| **D. Next.js con Supabase** | $54.580 a $63.150 | US$53,55 a US$61,96 | $654.980 a $757.820 |
| **E. API, trabajos y PostgreSQL en Railway** | $24.640 a $84.720 | US$24,18 a US$83,12 | $295.720 a $1.016.680 |
| **F. Lo mismo en Render** | $84.300 a $107.040 | US$82,70 a US$105,02 | $1.011.580 a $1.284.490 |
| **G. Producto en crecimiento** | $276.250 a $415.450 | US$271,02 a US$407,60 | $3.314.940 a $4.985.440 |

## A. Gratis para probar
Sitio en Cloudflare y Supabase Free. **Se pausa** tras una semana sin uso y **no respalda**. Bien para una demo o algo personal; no para un cliente. Exporta los datos de vez en cuando.
**Cambia cuando:** alguien dependa de ella.

## B. Un servidor con SQLite
Lightsail u otro servidor de 2 GB, con Docker Compose, Caddy para HTTPS y Litestream copiando a R2. Costo fijo y todo en un lugar. Ideal para herramientas internas y productos chicos.
**Exige:** parches, revisar el disco y ensayar la restauración. Si la máquina muere, hay que levantar otra.
**Cambia cuando:** hagan falta dos máquinas o aparezca `database is locked`.

## C. Un servidor con PostgreSQL propio
Lo mismo con 4 GB. Sirve si varios procesos escriben, o para telemetría moderada con TimescaleDB, que muchas bases administradas no ofrecen.
**Exige:** además, respaldo de la base con `pg_dump` diario fuera del servidor, o pgBackRest si perder un día es grave.
**Cambia cuando:** una caída de una hora cueste más que la diferencia con una base administrada.

## D. Next.js con Supabase
Vercel Pro con un desarrollador y Supabase Pro. Casi sin mantención, con login y archivos resueltos.
**Exige:** RLS bien hecho en cada tabla. Es código de seguridad, no configuración.
**Ata:** el login y las políticas viven en Supabase. La base es PostgreSQL y se puede mover; el resto se rehace.

## E. API, trabajos y PostgreSQL en Railway
Todo en contenedores con red privada. Se paga por uso promedio: si el proceso está quieto, cuesta poco; si carga un modelo en memoria, se nota en el rango.
**Exige:** definir el respaldo de la base y un límite de gasto.

## F. Lo mismo en Render
Tamaños fijos: cuesta más al inicio, varía menos. Conviene si el presupuesto debe ser estable.
**Se puede bajar** usando PostgreSQL como cola en vez de Key Value.

## G. Producto en crecimiento
D con dos desarrolladores, más cómputo, ambiente de pruebas y recuperación a un instante. Lo que más pesa es esa recuperación: cotízala con y sin ella, y decide según cuánto cuesta perder un día de datos.

## Sin precio aquí, pero válidos
- **Nube con región en Chile** (AWS, Google Cloud, Azure): cuando la ubicación o la empresa lo exigen. Cotiza con su calculadora.
- **Fly.io en Santiago con SQLite:** buena latencia y costo bajo. Confirma la tarifa de `scl`: los precios de la lista son de Virginia.
- **Servidor en la oficina:** suma equipo, luz, internet, respaldo afuera y a quien lo atiende. Para verlo desde fuera, un túnel o VPN, no puertos abiertos.
- **Coolify o Dokploy** en un servidor: panel al estilo Railway sobre tu máquina. Ahorra comandos, no la responsabilidad.
