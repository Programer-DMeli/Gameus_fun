# Contrato HTTP de memoria (hitos 0 y 1)

La aplicación consume rutas relativas a `/api`. La API directa se encuentra en `http://localhost:8000` y su documentación interactiva en [/docs](http://localhost:8000/docs).

## Operaciones

| Método y ruta | Entrada | Salida |
|---|---|---|
| GET `/health` | — | Estado saludable si PostgreSQL y Redis responden. |
| GET `/api/categories` | — | Lista de las cinco categorías disponibles. |
| GET `/api/categories/{category}` | Categoría | Lista de símbolos distintos. Una categoría desconocida devuelve una lista vacía. |
| POST `/api/game/start` | `{"category":"animales"}` | Estado público de una nueva partida. |
| POST `/api/game/flip` | `{"session_id":"…","index":0}` | Estado público después del movimiento. |
| GET `/api/game/status/{session_id}` | ID de partida | Estado público actualizado para reanudar o sincronizar el tablero. |
| POST `/api/scores` | `{"session_id":"…","user":"invitado"}` | Resultado persistido de una partida completada. |
| GET `/api/scores/{category}` | Categoría | Hasta 20 resultados, ordenados por movimientos, segundos e ID. |
| POST `/api/auth/register` | `email`, `username`, `password` | `access_token` y `token_type`. |
| POST `/api/auth/login` | `email`, `password` | `access_token` y `token_type`. |
| GET `/api/auth/me` | Token Bearer | `email`, `exp` e `iat`. |

### Estado de una partida

```json
{
  "session_id": "…",
  "category": "animales",
  "grid_size": 4,
  "cards": [
    {"id": 0, "label": null, "flipped": false, "matched": false}
  ],
  "moves": 0,
  "time_elapsed": 0,
  "completed": false,
  "hide_after_ms": 0
}
```

- Las partidas nuevas tienen seis parejas y doce cartas. Las partidas antiguas de ocho cartas se recuperan con su baraja original.
- `label` es nulo para cartas ocultas. El valor aparece al revelarlas y permanece visible si forman pareja.
- Un movimiento corresponde a la comparación de dos cartas. Durante una comparación incorrecta, el backend bloquea el tablero durante un segundo. El cliente puede consultar el estado tras el intervalo.
- El tiempo se calcula en el servidor y queda fijado al completar la partida.
- Redis conserva el estado durante 24 horas desde su creación. La identificación de una partida invitada se basa en su UUID. Las partidas iniciadas con un JWT válido se vinculan al ID de su usuario, que debe autenticarse en las operaciones posteriores.

### Resultado

```json
{
  "id": 42,
  "session_id": "…",
  "category": "animales",
  "user": "invitado",
  "moves": 8,
  "score": 8,
  "time_seconds": 24
}
```

La API conserva el alias `score` con el mismo valor que `moves`. Los movimientos y los segundos se extraen de la partida completada. En una partida autenticada, el nombre visible procede de la cuenta y el resultado se asocia a su ID. La clave única de sesión impide duplicar el resultado, incluso si se repite la solicitud tras expirar Redis. El invitado puede proporcionar un alias de clasificación.

### Errores y recuperación

| Estado | Significado |
|---|---|
| 400 | Categoría o índice inválido, cuenta duplicada. |
| 401 | Credenciales o token Bearer inválidos. |
| 403 | Acceso a una partida de otra cuenta. |
| 404 | Sesión inexistente o expirada. Se puede iniciar una nueva partida. |
| 409 | Partida incompleta o conflicto temporal de actualización. |
| 422 | Formato de solicitud inválido. |
| 503 | PostgreSQL o Redis temporalmente no disponibles. |

El cuerpo de los errores de aplicación contiene `detail`. Si una solicitud de movimiento falla, conviene consultar el estado de la partida antes de volver a jugar. Si falla el registro del resultado, puede repetirse `POST /api/scores` con el mismo identificador.

## Arquitectura y persistencia

- `app/domain/memory` contiene el catálogo, las entidades y las reglas de memoria.
- `app/application/use_cases` coordina el inicio, comparación, reanudación y registro de resultados mediante los contratos de `app/application/ports`.
- `app/adapters/outbound/redis` implementa las sesiones con actualizaciones optimistas atómicas. `app/adapters/outbound/postgres` implementa la persistencia idempotente y la clasificación con SQLAlchemy.
- Los routers existentes en `app/routes` utilizan los esquemas y dependencias de `app/adapters/inbound/http`.
- Al arrancar, la migración `v001_score_owner` añade una columna nullable con referencia a usuarios en las puntuaciones existentes. Los resultados anteriores se conservan.
- Las cuentas nuevas utilizan hash PBKDF2 con sal. Las contraseñas de cuentas anteriores se actualizan al autenticar correctamente a sus titulares.

## Verificación

Desde la carpeta `gameus/`:

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
Get-Content -Raw backend/tests/test_game_flow.py | docker compose exec -T backend python -
```

La prueba integrada crea cuentas y resultados de prueba en los servicios activos. Comprueba las cinco categorías, errores recuperables, autenticación, propiedad de partidas y resultados, y solicitudes concurrentes.

Para ejecutar las pruebas independientes de infraestructura:

```powershell
cd backend
python -m unittest discover -s tests -p test_memory.py -v
```
