# Entrevista

Omite lo que el proyecto ya responde. Primera ronda de hasta cuatro preguntas; la segunda, solo lo que aplique. Si hay herramienta de preguntas con opciones, úsala, con "no sé, recomiéndame".

## Ronda 1

1. **Lenguaje:** Python o JavaScript. En JavaScript recomienda TypeScript, y respeta la decisión.
2. **Framework:** FastAPI, Flask o Django; Express o NestJS.
3. **Base de datos, ORM y migraciones:**

   | Framework | ORM habitual | Migraciones |
   |---|---|---|
   | FastAPI | SQLAlchemy 2 | **Alembic** |
   | Flask | SQLAlchemy 2 | **Alembic**, solo o con Flask-Migrate |
   | Django | ORM de Django | **Las propias de Django**; Alembic no corresponde |
   | Express, NestJS | Drizzle, Prisma, TypeORM o Kysely | **La de cada uno:** drizzle-kit, Prisma Migrate, TypeORM migrations, kysely-ctl |

4. **Quién se autentica y desde dónde:** personas en un navegador, app móvil, otros servicios, clientes empresariales con su propio SSO, nadie.

## Ronda 2

**Si hay usuarios:** ¿cuentas propias, proveedores (Google, Microsoft), SSO empresarial (OIDC o SAML)? ¿Qué roles y qué puede hacer cada uno? ¿Varias organizaciones aisladas? ¿Segundo factor?

**Si hay trabajo asíncrono:** ¿qué tarda más de un segundo o depende de terceros? ¿Qué pasa si se pierde o se repite? ¿Alguien más debe enterarse del evento? ¿Qué existe ya: Redis, RabbitMQ, Kafka?

**Si hay RAG:** ¿qué documentos, cuántos y cada cuánto cambian? ¿Todos los usuarios pueden ver todos? ¿Pueden salir a un proveedor externo de modelos? ¿Cómo se sabrá si responde bien?

**Límites y plazos:** ¿volumen esperado y picos? ¿Operaciones caras? ¿Planes con cuotas? ¿Qué demora tolera el usuario?

**Entorno:** dónde se despliega, qué proxy o balanceador hay delante, un proceso o varios, normas aplicables.

**Al auditar, además:** ¿qué duele, desde cuándo? ¿Hay entorno de pruebas que pueda ejecutar? ¿Qué no se puede tocar?

## Recomendar

| Situación | Punto de partida |
|---|---|
| Producto con panel de administración, cuentas y formularios | **Django** |
| API tipada, mucha espera de red, IA o datos en Python | **FastAPI** |
| Servicio pequeño, o app existente con plantillas | **Flask** |
| API en TypeScript, equipo mediano o grande, muchos módulos | **NestJS** |
| API en JavaScript pequeña, equipo que prefiere decidir su estructura | **Express** |

El lenguaje y framework que el equipo domina pesan más que cualquier comparación de rendimiento: la base de datos suele ser el límite, no el framework.

| Autenticación | Punto de partida |
|---|---|
| Web propia, mismo dominio | **Sesión en cookie**, no JWT en el navegador |
| SPA con API en otro dominio | Un backend para el frontend (BFF) que guarda los tokens, o la misma sesión bajo un solo sitio |
| App móvil nativa | OIDC con PKCE; token de acceso corto y refresco rotatorio en el almacén seguro del sistema |
| Entre servicios | Credenciales de cliente OAuth, mTLS o identidad de la nube |
| Clientes que integran tu API | Claves de API con alcance, u OAuth |
| Empresas con SSO | OIDC; SAML solo si el cliente lo exige, mediante un intermediario |

Presenta una recomendación, la alternativa seria y qué haría cambiar la decisión.
