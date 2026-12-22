# NestJS

Pieza base: `assets/codigo/javascript/nestjs_base.ts`, con `borde.mjs` y `limitador.mjs`, probada con NestJS 12.7 sobre Express 5. Referencia de la comunidad: github.com/Kadajett/agent-nestjs-skills.

## NestJS 12
- Paquetes en ESM. Una aplicación CommonJS puede actualizar y seguir así; migrar la tuya es opcional. Requiere Node 20.19 o 22.12 en adelante.
- **Standard Schema:** `@Body({ schema })` con Zod, Valibot o ArkType. El decorador **solo anota**: sin `StandardSchemaValidationPipe` global **no se valida nada**. `ValidationPipe` con `class-validator` sigue admitido.
- `StandardSchemaSerializerInterceptor` con `@SerializeOptions({ schema })` para la salida.
- Los *hooks* de ciclo de vida cambiaron de orden: revisa arranque y cierre si dependen entre sí.
- `nest upgrade --dry-run` informa antes de tocar. Guía: docs.nestjs.com/migration-guide.

## Orden de una solicitud
Middleware → guards → interceptores → pipes → controlador → interceptores → filtros de excepción.

Los **guards corren antes que los pipes**: el cuerpo aún no está validado al autorizar. No decidas permisos con `req.body`.

## Módulos e inyección
- Un módulo por dominio. Exporta el servicio, no el repositorio. `@Global()` solo para infraestructura.
- `forwardRef` avisa de una dependencia circular: extrae lo común o usa un evento.
- Alcance único por defecto. `Scope.REQUEST` se contagia a quien lo inyecta y recrea todo en cada solicitud; para el contexto, `AsyncLocalStorage` (`nestjs-cls`).
- No guardes datos del usuario en propiedades de un servicio: es compartido entre todas las solicitudes.
- Con `tsx`, esbuild u otros que no emiten metadatos, inyecta con `@Inject(Clase)` explícito.

## Validación
Elige **una** vía. Con esquemas, `z.strictObject` rechaza campos de más. Con clases:
```ts
new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true })
```
Sin `whitelist`, lo no declarado llega al servicio. Los tipos `interface` no se validan: desaparecen al compilar.

## Acceso denegado por defecto
```ts
import { CanActivate, ExecutionContext, ForbiddenException, Inject, Injectable, SetMetadata, UnauthorizedException } from "@nestjs/common";
import { Reflector } from "@nestjs/core";

export const Publico = () => SetMetadata("acceso", "publico");
export const Exige = (permiso: string) => SetMetadata("acceso", permiso);

@Injectable()
export class AccesoGuard implements CanActivate {
  constructor(@Inject(Reflector) private readonly reflector: Reflector) {}
  canActivate(ctx: ExecutionContext) {
    const acceso = this.reflector.getAllAndOverride<string | undefined>("acceso", [ctx.getHandler(), ctx.getClass()]);
    if (acceso === "publico") return true;
    if (!acceso) throw new ForbiddenException(); // ruta sin declarar: cerrada
    const { usuario } = ctx.switchToHttp().getRequest(); // lo carga un guard anterior, desde la sesión
    if (!usuario) throw new UnauthorizedException();
    if (!usuario.permisos.has(acceso)) throw new ForbiddenException();
    return true;
  }
}
// { provide: APP_GUARD, useClass: AccesoGuard }, después del guard de sesión y con @Publico() en SaludController
```
Los guards globales corren en el orden en que se declaran. En WebSocket y microservicios no hay `Request`: `switchToHttp()` no sirve, y esas entradas necesitan su propio guard. El nivel de objeto va en el servicio.

## Datos
TypeORM, Drizzle o Prisma (atención a la versión, en `comun.md`). Transacción en el servicio. Con TypeORM: `synchronize: false`, `migrationsRun: false` y migraciones como paso del despliegue.

## Límites, colas y tareas
- `@nestjs/throttler` guarda en **memoria** por defecto: con varios procesos, el límite se multiplica. La pieza base usa Valkey.
- `@nestjs/bullmq` para colas; el trabajador, en otro proceso con `NestFactory.createApplicationContext`. BullMQ 6 pide que le entregues el cliente.
- `@nestjs/schedule` ejecuta en **cada** réplica: bloqueo, o un solo programador.
- `EventEmitter2` vive en el proceso: se pierde al reiniciar. Para lo que importa, outbox.

## Otros
- `enableShutdownHooks()` es obligatorio para cerrar conexiones.
- Fastify es más rápido; mide si importa. `borde.mjs` es para Express.
- Swagger solo fuera de producción, o protegido.
- Pruebas: `Test.createTestingModule` con la aplicación real y sus guards globales. Reemplazar guards en todas las pruebas esconde rutas abiertas.

## Al auditar
- [ ] `schema` sin el pipe global; `ValidationPipe` sin `whitelist`
- [ ] Rutas sin guard; guards solo por controlador
- [ ] Entidades devueltas directamente
- [ ] `Scope.REQUEST` extendido; estado en servicios
- [ ] `synchronize: true`
- [ ] Throttler en memoria con varias réplicas
