# Arquitectura

[Dos o tres frases: las piezas y el recorrido principal.]

```mermaid
flowchart LR
  U([Persona]) -->|HTTPS| W[Panel]
  W --> A[API]
  A --> D[(Base de datos)]
```

## Piezas
| Pieza | Responsabilidad | Carpeta |
|---|---|---|
| [Pieza] | [Qué hace y qué no hace] | `[ruta]` |

## Límites e invariantes
- [Algo que siempre debe cumplirse, y qué se rompe si no]

## Servicios externos
- [Servicio]: [para qué, y qué pasa si cae]
