// Base de NestJS 12 con la plataforma Express. Reutiliza borde.mjs y limitador.mjs.
import { ArgumentsHost, CanActivate, Catch, Controller, ExceptionFilter, ExecutionContext, Get, HttpException, Inject,
  Injectable, Module, OnApplicationShutdown, ServiceUnavailableException, SetMetadata, StandardSchemaValidationPipe } from "@nestjs/common";
import { APP_FILTER, APP_GUARD, APP_PIPE, NestFactory, Reflector } from "@nestjs/core";
import type { NestExpressApplication } from "@nestjs/platform-express";
import type { Response } from "express";
import helmet from "helmet";
import { Valkey } from "iovalkey";
// @ts-ignore módulos JavaScript sin tipos
import { mismoOrigen, pedidoId, plazo, problema } from "./borde.mjs";
// @ts-ignore
import { crearLimitador, identidadIp } from "./limitador.mjs";

export type Regla = { nombre: string; capacidad: number; porSegundo: number; abiertoSiFalla?: boolean };
export const Limite = (r: Regla) => SetMetadata("limite", r);
const CACHE = Symbol("CACHE");

@Injectable()
export class LimiteGuard implements CanActivate {
  private readonly consumir;
  constructor(@Inject(CACHE) cache: Valkey, @Inject(Reflector) private readonly reflector: Reflector) {
    this.consumir = crearLimitador(cache);
  }
  async canActivate(ctx: ExecutionContext) {
    const regla = this.reflector.getAllAndOverride<Regla | undefined>("limite", [ctx.getHandler(), ctx.getClass()]);
    if (!regla) return true;
    const req = ctx.switchToHttp().getRequest();
    const r = await this.consumir(regla, req.usuario?.id ?? identidadIp(req.ip));
    if (r.permitido) return true;
    ctx.switchToHttp().getResponse<Response>().set("Retry-After", String(Math.max(1, r.esperaS)));
    throw new HttpException("Demasiadas solicitudes", 429);
  }
}

@Catch()
export class ProblemaFilter implements ExceptionFilter {
  catch(err: any, host: ArgumentsHost) {
    const res = host.switchToHttp().getResponse<Response>();
    if (res.headersSent) return;
    if (err instanceof HttpException) {
      const r: any = err.getResponse();
      const detalle = typeof r === "object" && Array.isArray(r.message) ? { errors: r.message } : {};
      return problema(res, err.getStatus(), err.getStatus() >= 500 ? "No disponible" : typeof r === "object" && "errors" in detalle ? "Datos no válidos" : err.message, detalle);
    }
    // Errores 4xx del lector de cuerpo (tamaño, JSON mal formado)
    if (err?.status >= 400 && err?.status < 500) return problema(res, err.status, err.status === 413 ? "Cuerpo demasiado grande" : "Solicitud no válida");
    console.error({ err, pedidoId: res.locals.pedidoId }, "error no controlado");
    return problema(res, 500, "Error interno");
  }
}

@Controller("salud")
export class SaludController {
  constructor(@Inject(CACHE) private readonly cache: Valkey) {}
  @Get("viva") viva() { return { estado: "ok" }; }
  @Get("lista") async lista() {
    try { await this.cache.ping(); } catch { throw new ServiceUnavailableException(); }
    return { estado: "ok" };
  }
}

@Module({
  controllers: [SaludController],
  providers: [
    { provide: CACHE, useFactory: () => {
      const c = new Valkey(process.env.VALKEY_URL!, { maxRetriesPerRequest: 1, commandTimeout: 500, enableOfflineQueue: false });
      c.on("error", (e: Error) => console.warn("valkey", e.message));
      return c;
    } },
    { provide: APP_PIPE, useClass: StandardSchemaValidationPipe }, // Zod en @Body({ schema })
    { provide: APP_GUARD, useClass: LimiteGuard },
    { provide: APP_FILTER, useClass: ProblemaFilter },
  ],
})
export class BaseModule implements OnApplicationShutdown {
  constructor(@Inject(CACHE) private readonly cache: Valkey) {}
  async onApplicationShutdown() { await this.cache.quit().catch(() => {}); }
}

export async function arrancar(modulo: any, puerto: number) {
  const app = await NestFactory.create<NestExpressApplication>(modulo, { bodyParser: false });
  app.set("trust proxy", Number(process.env.PROXIES ?? 0));
  app.disable("x-powered-by");
  app.use(pedidoId, helmet({ contentSecurityPolicy: { useDefaults: false, directives: { defaultSrc: ["'none'"], frameAncestors: ["'none'"] } } }),
    mismoOrigen((process.env.ORIGENES ?? "").split(",").filter(Boolean)), plazo(Number(process.env.PLAZO_MS ?? 15_000)));
  app.useBodyParser("json", { limit: "1mb" });
  app.enableShutdownHooks();
  await app.listen(puerto);
  return app;
}
