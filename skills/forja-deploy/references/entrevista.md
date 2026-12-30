# Preguntas para elegir despliegue

Una sola tanda, máximo ocho. Quita las que respondan `docs/BRIEF.md`, el código o la conversación. Ofrece respuestas aproximadas: casi nadie sabe su tráfico exacto.

1. **Uso.** ¿Cuántas personas lo usarán, cuántas a la vez en la peor hora, y cuántas esperas en un año?
2. **Si se cae.** ¿Qué pasa si está abajo diez minutos, una hora o un día? ¿Y si se pierden los datos de hoy?
3. **Presupuesto.** ¿Cuánto es cómodo pagar al mes, en pesos? ¿Hay un tope que no se puede pasar?
4. **Quién lo mantiene.** ¿Alguien sabe administrar un servidor Linux y tiene tiempo, o prefieres que no haya nada que mantener?
5. **Datos.** ¿Cuánto pesan hoy la base y los archivos, y cuánto crecen al mes? ¿Hay datos personales, de salud o de clientes con contrato?
6. **Ubicación.** ¿Los usuarios están en Chile? ¿Alguien exige que los datos se queden en el país?
7. **Lo que ya hay.** ¿Cuentas, créditos, servidores propios, dominio, un área de TI con reglas?
8. **Quién paga.** ¿Persona, o empresa contribuyente de IVA? Cambia el costo real.

## Traducir respuestas a requisitos

| Dijo | Implica |
|---|---|
| "Lo uso yo" o "es una prueba" | Gratis sirve. Avisa qué se pausa |
| "Lo usa mi equipo, menos de 50" | Un servidor chico alcanza de sobra |
| "Clientes que pagan" | Nada gratuito en la base. Respaldo diario como mínimo, y avisos de caída |
| "Si se cae una hora, perdemos plata" | Base administrada; recuperación a un instante; quizá dos copias de la API |
| "Nadie sabe de servidores" | Plataforma administrada aunque cueste más |
| "Sensores cada segundo" | Mira volumen y retención con `forja-db` antes de cotizar |
| "Los datos no pueden salir de Chile" | Región chilena de una nube grande, o servidor en el país. Ver `chile.md` |
| "No sé cuánta gente" | Cotiza normal y alto, y elige algo con tope de gasto |

## Cuentas rápidas

- **Solicitudes al mes** ≈ personas activas al día × páginas por visita × llamadas por página × 30.
- **Salida de datos** ≈ visitas al mes × peso de la página. Una página de 2 MB con 10.000 visitas son 20 GB. Las imágenes y los videos dominan.
- **En la peor hora** suele concentrarse entre 10 y 20 % del día.
- **Crecimiento de la base** = filas por día × bytes por fila × 1,5 por índices. Para telemetría, la calculadora de `forja-db`.
- **Memoria de una API:** mídela andando. Como partida, 150 a 300 MB por proceso en Node o Python sin modelos.

Muestra la cuenta en una línea: "supuse 200 personas al día, unas 90 mil solicitudes al mes".
