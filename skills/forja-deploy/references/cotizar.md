# Cotizar

Una cotización útil dice cuánto, de qué depende y qué quedó fuera. Un número solo, sin supuestos, engaña.

## El archivo de escenarios

Guárdalo en `audit/deploy/escenarios.json`. Hay uno completo en `assets/escenarios-ejemplo.json`.

```json
{
  "proyecto": "Taller de bicicletas",
  "iva": "costo",
  "opciones": [
    {
      "nombre": "Un servidor con SQLite",
      "para": "Lo más barato que cumple. Alguien debe cuidar el servidor.",
      "items": [
        {"id": "lightsail-2gb", "uso": {"instantaneas_gb": [20, 60]}},
        {"id": "cloudflare-r2", "uso": {"archivos_gb": [5, 30]}},
        {"nombre": "Dominio .cl", "clp": 0, "cada": "anio", "fuente": "https://www.nic.cl"},
        {"nombre": "Mantención", "horas": [1, 3], "clp_hora": 25000}
      ]
    }
  ]
}
```

- **`id`**: un servicio de `assets/precios.json`. `cotizar.py --listar supabase` muestra cuáles hay y qué uso cobran.
- **`uso`**: cantidades **por mes**. Un número, o `[normal, alto]`. `_m` son millones; `_gb`, gigabytes; `_h`, horas.
- **`cantidad`**: personas o copias. En planes por persona, multiplica solo el valor fijo.
- **A mano**: `nombre` más `usd`, `eur` o `clp`, con `cada` (`mes`, `anio`, `unica`) y **`fuente` obligatoria**. Si ya trae IVA o no lleva, `"iva": false`.
- **`horas`** con `clp_hora`: trabajo de personas.
- **`iva`**: `costo` lo suma al total; `credito` lo muestra aparte.

En el ejemplo, el dominio está en 0 para que lo completes con el valor de hoy: no lo dejes así.

## Cómo sale el número

- **Dólar:** consulta el observado en mindicador.cl. Sin red, usa el de referencia y lo avisa: repite con `--dolar`. Con precios en euros, también `--euro`.
- **Railway:** se paga el mayor entre el mínimo del plan y el uso. RAM y CPU son el **promedio** del mes.
- **Vercel Pro:** trae crédito de uso, y el script lo descuenta una vez.
- **"Sin estimar"** en una fila significa que ese uso puede cobrar y no lo pusiste. Complétalo o dilo.
- **"No cabe"** significa que el plan gratuito no alcanza: esa opción no se puede recomendar para ese caso.

## Antes de entregar

1. **Abre las fuentes** de la opción recomendada y compara. Si un precio cambió, corrígelo en `precios.json`, con la fecha. Si la skill está en una carpeta de solo lectura, ponlo a mano en el escenario, con su fuente.
2. **Nube grande:** el script no trae AWS, Azure ni Google fuera de Lightsail, a propósito: dependen de región, compromiso y tráfico. Usa su calculadora oficial y anota el enlace del resultado como fuente.
3. **Pregúntate qué falta.** Lo que suele olvidarse: salida de datos, respaldos e instantáneas, ambiente de pruebas, asientos por persona, registros, correo, dominio, licencias (SQL Server, Highcharts), soporte y las horas de alguien.
4. **Redondea al contarlo.** "Cerca de $55.000 al mes" se entiende; el detalle queda en el archivo.

## Cómo presentarlo

Tres opciones, una recomendada, y por cada una: total mensual en CLP con USD al lado, qué resuelve, qué exige de ustedes y **cuándo se queda chica**. Después, qué no está incluido. Cierra con la decisión que se necesita.

No presentes como ahorro algo que traslada trabajo al usuario sin decirlo.
