# [Qué pasa, en palabras de quien usa el sistema]

[Cuándo ocurre, cada cuánto y por qué importa.]

```mermaid
sequenceDiagram
  participant P as Persona
  participant A as API
  participant D as Base de datos
  P->>A: [acción]
  A->>D: [qué guarda o lee]
  D-->>A: [respuesta]
  A-->>P: [qué recibe]
```

## Si algo falla
1. [Falla]: [qué ve la persona y qué hace el sistema]

## En el código
- `[ruta/archivo]`: [paso que resuelve]
