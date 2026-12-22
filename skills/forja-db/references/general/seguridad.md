# Seguridad

## Accesos
- **Tres roles como mínimo:** dueño que migra, aplicación que lee y escribe, y solo lectura para reportes y auditoría. La app no debe poder ejecutar `DROP TABLE`.
- Personas con cuenta propia, idealmente desde el directorio corporativo. Sin cuentas compartidas ni uso cotidiano del superusuario.
- La base no se expone a internet: red privada, reglas de origen y TLS **con verificación de certificado**.
- Secretos en un gestor o variables de entorno, nunca en el repositorio. Si uno se filtró, hay que **rotarlo**: borrarlo del código no lo quita del historial.

## Consultas
Siempre parametrizadas. Los nombres de tabla o columna no admiten parámetros: valídalos contra una lista fija. Revisa el SQL dinámico dentro de procedimientos y los métodos `raw` del ORM.

## Aislamiento por filas
La seguridad por filas (PostgreSQL, SQL Server, Oracle) hace que un filtro olvidado en la app no exponga a otro cliente. Al usarla:
- Pruébala con el **rol real** de la app: dueños y superusuarios suelen quedar exentos.
- Con pool, fija la identidad **por transacción**, o se filtrará a la petición siguiente.
- Indexa la columna de la política y revisa el plan.

## Datos sensibles
- Clasifica: qué es personal, financiero, de salud. Lo que no se necesita, no se guarda.
- Cifrado en reposo protege discos y respaldos robados, no de quien tiene una cuenta. Para campos muy sensibles, cifrado desde la app, con las claves fuera de la base. No podrás buscar ni ordenar por ellos con normalidad.
- Contraseñas: Argon2id, scrypt o bcrypt. No SHA-256 ni cifrado reversible.
- Entornos de prueba con datos sintéticos o anonimizados. Quitar el nombre no basta si quedan combinaciones únicas.
- Los respaldos y registros contienen los mismos datos: mismos controles, y un plazo.
- Define cómo se atiende una solicitud de eliminación, incluidos historial y agregados.

Las normas dependen del país y el rubro. Señala lo técnico y recomienda que lo legal lo confirme un especialista.

## Auditoría
Registra accesos administrativos, cambios de permisos y consultas a datos sensibles si la norma lo exige, en un lugar que el auditado no pueda modificar.
