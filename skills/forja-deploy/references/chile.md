# Desplegar para Chile

Verificado el 2026-12-30. Impuestos y leyes cambian: confirma en la fuente. Esto orienta; no reemplaza a un contador ni a un abogado.

## Dónde queda el servidor

| Dónde | Opciones |
|---|---|
| **Santiago** | AWS `sa-west-1`, abierta el 14 de diciembre de 2026, hay que activarla en la cuenta; Google Cloud `southamerica-west1`; Azure Chile Central; Fly.io `scl` |
| **São Paulo** | AWS, incluida Lightsail con la mitad de la transferencia; Google Cloud; Azure; Fly.io `gru`; Vercel y Supabase ofrecen región ahí |
| **Este de Estados Unidos** | Casi todos, y suele ser lo más barato |

- La demora desde Chile a Estados Unidos se nota si cada pantalla hace muchas llamadas en cadena, y casi nada en una app bien hecha con el sitio en una red de distribución. **Mídela** antes de pagar más por cercanía.
- Una región nueva no trae todos los servicios ni tamaños. Confirma los que necesitas, y cotiza con la calculadora oficial: esta skill no tiene esos precios.
- API y base, siempre en la misma región.

Fuentes: https://aws.amazon.com/blogs/infrastructure-sustainability/now-open-aws-south-america-chile-region/

## IVA de los servicios extranjeros

Los servicios remotos prestados desde el extranjero pagan **19 % de IVA**.

| Quién contrata | Qué ocurre | En la cotización |
|---|---|---|
| Persona, o empresa que no es contribuyente de IVA | Lo cobra el proveedor, o la tarjeta si está en la nómina del SII | `"iva": "costo"` |
| Empresa contribuyente de IVA | Informa su RUT al proveedor, emite **factura de compra** y declara el impuesto. Puede usarlo como crédito fiscal si cumple los requisitos | `"iva": "credito"` |

Dilo en la entrega, porque la diferencia es casi un quinto. Quien lleve la contabilidad confirma el caso.

Fuentes: https://www.sii.cl/vat/faq1_esp.html · https://www.sii.cl/preguntas_frecuentes/iva_serv_digitales/001_200_7773.htm

## Dólar

La mayoría cobra en USD con tarjeta. El banco aplica **su** tipo de cambio, no el observado, y puede cobrar comisión. Con ingresos en pesos, deja holgura: en 2026 el dólar observado se movió entre cerca de $854 y $1.044.

## Datos personales

La Ley 21.719 cambia las reglas de datos personales y crea una agencia que puede multar. Iba a regir el 1 de diciembre de 2026, pero la **Ley 21.855 la aplazó al 15 de octubre de 2027**. Muchas guías siguen mostrando la fecha antigua. Mientras tanto rige la Ley 19.628.

Lo que conviene dejar listo al elegir dónde desplegar:
- Saber en qué país queda cada copia de los datos, incluidos respaldos y registros.
- Contrato o términos de tratamiento de datos con cada proveedor.
- Poder borrar o exportar los datos de una persona.
- No guardar datos personales en los registros de la aplicación.

Si hay datos de salud, de menores o un contrato que fija ubicación, pide revisión legal antes de contratar.

Fuente: https://www.garrigues.com/node/16427

## Dominio

`.cl` se inscribe en https://www.nic.cl. A nombre del negocio, con un correo que no dependa de una sola persona y renovación con aviso.
