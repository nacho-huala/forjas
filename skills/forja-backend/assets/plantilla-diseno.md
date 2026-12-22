# Diseño de Backend - [YYYY-MM-DD HH:MM]

## Contexto
- **Producto, usuarios y volumen:** [...]
- **Lenguaje, framework y versiones:** [...]
- **Base, ORM y migraciones:** [...]
- **Despliegue y proxies delante:** [...]
- **Normas y datos sensibles:** [...]
- **Supuestos sin confirmar:** [...]

## Decisiones
| Tema | Elegido | Alternativa | Qué haría cambiarla |
|------|---------|-------------|---------------------|

## Amenazas principales
| Quién y qué busca | Por dónde | Defensa |
|-------------------|-----------|---------|

## Módulos
[Diagrama o lista, con dependencias]

## Endpoints
| Método y ruta | Acceso | Objeto acotado por | Entrada / salida | Idempotente | Límite | Plazo |
|---------------|--------|--------------------|------------------|-------------|--------|-------|

## Identidad y permisos
- **Autenticación, sesión y revocación:** [...]
- **OAuth / OIDC / SSO:** [...] o [no aplica]

| Permiso | [Rol A] | [Rol B] |
|---------|---------|---------|

## Trabajo asíncrono
| Tarea o evento | Disparador | Si se repite | Si falla definitivamente | Plazo |
|----------------|------------|--------------|--------------------------|-------|

## RAG
[Fuentes, permisos, evaluación, tope de gasto] o [no aplica]

## Límites y plazos
| Nivel | Valor |
|-------|-------|

## Fuera de esta etapa
- [...]

## Verificación
- [ ] Todas las rutas declaran acceso · [ ] Pruebas de rechazo · [ ] Auditor · [ ] Probador · [ ] Migraciones desde cero · [ ] Cierre ordenado · [ ] Dependencia caída
