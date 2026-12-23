# Contrato HTTP de memoria, acertijos, diccionario, cuentas y progreso (hitos 0 a 6)

La aplicación consume rutas relativas a `/api`. La API directa se encuentra en `http://localhost:8000` y su documentación interactiva en [/docs](http://localhost:8000/docs).

## Operaciones

| Método y ruta | Entrada | Salida |
|---|---|---|
| GET `/health` | — | Estado saludable si PostgreSQL y Redis responden. |
| GET `/api/categories` | — | Lista de las cinco categorías disponibles. |
| GET `/api/categories/{category}` | Categoría | Lista de símbolos distintos. Una categoría desconocida devuelve una lista vacía. |
| POST `/api/game/start` | `{"category":"animales"}` o `{"category":"es-matices","mode":"vocabulary"}` | Estado público de una nueva partida. |
| POST `/api/game/flip` | `{"session_id":"…","index":0}` | Estado público después del movimiento. |
| GET `/api/game/status/{session_id}` | ID de partida | Estado público actualizado para reanudar o sincronizar el tablero. |
| POST `/api/scores` | `{"session_id":"…","user":"invitado"}` | Resultado persistido de una partida completada. |
| GET `/api/scores/{category}` | Categoría | Hasta 20 resultados, ordenados por movimientos, segundos e ID. |
| POST `/api/auth/register` | `email`, `username`, `password` | `access_token` y `token_type`. |
| POST `/api/auth/login` | `email`, `password` | `access_token` y `token_type`. |
| GET `/api/auth/me` | Token Bearer | `id`, `username`, `email`, `exp` e `iat`. |
| POST `/api/auth/logout` | Token Bearer | 204 al revocar la sesión actual. |
| GET `/api/auth/passkeys` | Token Bearer | Metadatos de llaves de acceso propias. |
| POST `/api/auth/passkeys/options` | Token Bearer, `name`, `password` | `registration_id` y opciones `public_key` de WebAuthn. |
| POST `/api/auth/passkeys/verify` | Token Bearer, `registration_id`, `credential` | Metadata de la credencial registrada tras verificarla. |
| POST `/api/auth/passkeys/{id}/revoke` | Token Bearer, `password` | Metadata de la credencial con fecha de revocación. |
| GET `/api/riddles` | Filtros opcionales `topic`, `difficulty` | Catálogo de títulos, temas y niveles. |
| POST `/api/riddles/start` | `{"riddle_id":"biblioteca-silenciosa"}` | Intento nuevo, pregunta y opciones. |
| GET `/api/riddles/status/{attempt_id}` | UUID del intento | Estado actualizado del intento y su resultado si está completado. |
| POST `/api/riddles/answer` | `{"attempt_id":"…","option_id":"b"}` | Intento completado con corrección y explicación. |
| GET `/api/vocabulary/collections` | — | Catálogo de colecciones, lengua, nivel y número de palabras. |
| GET `/api/vocabulary/collections/{collection_id}` | ID de colección | Colección y fichas de sus palabras. |
| GET `/api/vocabulary/words/{word_id}` | ID de palabra | Ficha con término, significado, definición y ejemplo. |
| GET `/api/vocabulary/saved` | Token Bearer | Fichas guardadas por la cuenta autenticada. |
| POST `/api/vocabulary/saved` | Token Bearer y `{"word_id":"es-efimero"}` | Ficha guardada de forma idempotente. |
| DELETE `/api/vocabulary/saved/{word_id}` | Token Bearer e ID de palabra | 204 al quitarla de la biblioteca. |
| GET `/api/progress/me` | Token Bearer, `limit` (1–100, por defecto 20), `offset` (por defecto 0) | Estadísticas, historial paginado, mejores marcas y fichas de palabras. |

### Estado de una partida

```json
{
  "session_id": "…",
  "category": "animales",
  "grid_size": 4,
  "cards": [
    {"id": 0, "label": null, "flipped": false, "matched": false, "kind": null}
  ],
  "moves": 0,
  "time_elapsed": 0,
  "completed": false,
  "hide_after_ms": 0,
  "mode": "memory",
  "matched_word_ids": []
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
  "time_seconds": 24,
  "mode": "memory",
  "word_ids": [],
  "completed_at": "2026-12-23T18:00:00Z"
}
```

La API conserva el alias `score` con el mismo valor que `moves`. Los movimientos, segundos y fecha de finalización se extraen de la partida completada. Los resultados anteriores a la migración pueden tener `completed_at: null`. En una partida autenticada, el nombre visible procede de la cuenta y el resultado se asocia a su ID. La clave única de sesión impide duplicar el resultado, incluso si se repite la solicitud tras expirar Redis. El invitado puede proporcionar un alias de clasificación.

### Acertijos

El catálogo `GET /api/riddles` devuelve elementos con `id`, `title`, `topic` y `difficulty`. Los temas disponibles son `logica`, `patrones`, `secuencias` y `deduccion`. Los niveles son `basico` e `intermedio`.

Para iniciar un reto se envía el ID elegido a `POST /api/riddles/start`. Su respuesta pública y la consulta de estado tienen la siguiente estructura.

```json
{
  "attempt_id": "…",
  "riddle": {
    "id": "biblioteca-silenciosa",
    "title": "La biblioteca silenciosa",
    "topic": "logica",
    "difficulty": "basico",
    "question": "Todos los libros prestados están etiquetados. Este libro no tiene etiqueta. ¿Qué conclusión es necesariamente verdadera?",
    "choices": [
      {"id": "a", "text": "Está prestado"},
      {"id": "b", "text": "No está prestado"},
      {"id": "c", "text": "Es un libro nuevo"},
      {"id": "d", "text": "Pertenece a otra biblioteca"}
    ]
  },
  "completed": false,
  "result": null
}
```

Después de elegir una opción, el cliente envía `attempt_id` y `option_id` a `POST /api/riddles/answer`. El servidor devuelve el mismo contrato con `completed: true` y el objeto `result`.

```json
{
  "selected_option_id": "b",
  "correct_option_id": "b",
  "is_correct": true,
  "explanation": "Si todos los libros prestados tienen etiqueta, un libro sin etiqueta no puede estar prestado. Es la contraposición de la regla.",
  "time_seconds": 14
}
```

- La pregunta y las opciones se entregan al iniciar el intento. La solución y la explicación aparecen únicamente tras una respuesta válida.
- Cada intento tiene una sola respuesta definitiva. Una respuesta incorrecta también completa el intento y muestra la explicación.
- El UUID identifica un intento de invitado. Si se inició con JWT, el mismo usuario debe autenticarse al consultarlo o responder. El servidor determina el usuario, la corrección y el tiempo.
- Repetir la misma respuesta devuelve el resultado persistido, incluso después de recargar la página o perder la respuesta HTTP. Una opción distinta para un intento completado devuelve 409. Para volver a resolver el reto se inicia otro intento explícitamente.

### Diccionario dinámico

El catálogo contiene tres colecciones de seis palabras. Cada ficha puede consultarse individualmente con `GET /api/vocabulary/words/{word_id}`.

```json
{
  "id": "es-efimero",
  "collection_id": "es-matices",
  "term": "Efímero",
  "meaning": "Que dura poco tiempo",
  "definition": "Que tiene una duración breve o desaparece pronto.",
  "example": "La lluvia dejó un arcoíris efímero."
}
```

Para practicar una colección se utiliza el motor compartido de memoria.

```json
{"category": "es-matices", "mode": "vocabulary"}
```

- Cada pareja consiste en una carta con el término y otra con su significado. El identificador interno `pair_id` permite comparar textos diferentes.
- El contrato de las cartas mantiene `label` y añade `kind` con los valores `word` o `meaning` únicamente al revelar la carta.
- El estado `matched_word_ids` contiene los IDs de las palabras emparejadas. El cliente consulta su ficha y ofrece la opción de guardar después del acierto.
- La biblioteca requiere un JWT válido. Guardar dos veces la misma palabra produce un único registro por usuario y palabra. La consulta y eliminación se limitan a la cuenta autenticada.
- Para repasar palabras guardadas, se envía `{"category":"saved","mode":"vocabulary"}` con el token de la cuenta. La baraja contiene entre una y seis parejas seleccionadas de su biblioteca.
- La puntuación de una partida de vocabulario se registra mediante `POST /api/scores`, con `mode: "vocabulary"` y `word_ids` derivados de las parejas comprobadas por el servidor. Los resultados de memoria conservan `mode: "memory"` y una lista vacía.

La exploración y las partidas de colecciones están disponibles para invitados. El acceso de cuenta desde el diccionario permite iniciar sesión o registrarse para guardar y repasar. Una partida iniciada como invitado conserva esa identidad aunque el jugador se autentique para guardar una palabra durante la partida.

### Cuentas y sesiones

El registro y el inicio de sesión devuelven `access_token` y `token_type: "bearer"`. El frontend envía `Authorization: Bearer <access_token>` en las solicitudes autenticadas. El JWT identifica la cuenta mediante su ID estable y tiene una duración predeterminada de 30 minutos. Los tokens anteriores que conservan una firma válida pueden identificar la cuenta mediante correo. `GET /api/auth/me` devuelve el ID, nombre de usuario, correo y fechas de emisión y expiración.

`POST /api/auth/logout` revoca el identificador de la sesión JWT en Redis hasta la fecha de expiración del token. Las operaciones autenticadas posteriores con ese token reciben 401. El invitado conserva acceso a la memoria, los acertijos y las colecciones públicas. Las actividades iniciadas como invitado conservan esa identidad, incluso si el jugador inicia sesión antes de completarlas.

### Progreso personal

`GET /api/progress/me?limit=10&offset=0` utiliza exclusivamente la identidad de la cuenta autenticada. Una respuesta de una cuenta sin actividad tiene esta estructura.

```json
{
  "summary": {
    "memory_games": 0,
    "vocabulary_games": 0,
    "riddles_answered": 0,
    "riddles_correct": 0,
    "riddle_accuracy": null,
    "words_learned": 0,
    "words_saved": 0,
    "total_time_seconds": 0,
    "total_activities": 0
  },
  "history": [],
  "history_total": 0,
  "best_results": [],
  "learned_words": [],
  "saved_words": []
}
```

Cada elemento de `history` incluye los siguientes campos.

```json
{
  "id": "game:42",
  "mode": "memory",
  "category": "animales",
  "title": "Animales",
  "completed_at": "2026-12-23T18:00:00Z",
  "time_seconds": 24,
  "moves": 8,
  "is_correct": null,
  "word_ids": []
}
```

- El modo es `memory`, `vocabulary` o `riddle`. En los acertijos, `moves` es nulo y `is_correct` indica el resultado de la respuesta.
- El historial contiene únicamente partidas registradas e intentos completados. Se ordena por fecha descendente y coloca al final los resultados sin fecha registrada.
- `limit` y `offset` paginan el historial. Las estadísticas, mejores marcas y listas de palabras corresponden al conjunto completo de actividad de la cuenta.
- Las mejores marcas de memoria y vocabulario se eligen por el menor número de movimientos y, en caso de empate, el menor tiempo, dentro de cada modalidad y categoría.
- El porcentaje de aciertos se calcula sobre los intentos de acertijos completados y es nulo si no hay ninguno. Las palabras aprendidas se cuentan una vez por ID a partir de partidas de vocabulario completadas. Las listas de palabras contienen las fichas del catálogo.

### Llaves de acceso

El panel personal prepara la administración de credenciales WebAuthn para el futuro flujo de autenticación mediante passkeys. La sesión actual se obtiene con correo y contraseña.

1. Enviar `{"name":"Mi portátil","password":"…"}` a `POST /api/auth/passkeys/options`. El servidor vuelve a comprobar la contraseña y genera un desafío aleatorio asociado a la cuenta, al token actual y a un ID de registro. El desafío expira en cinco minutos.
2. Utilizar las opciones `public_key` en `navigator.credentials.create()`, convirtiendo los campos Base64URL al formato binario que necesita el navegador.
3. Enviar `registration_id` y `credential` a `POST /api/auth/passkeys/verify`. La credencial contiene `id`, `rawId`, `type: "public-key"` y `response` con `clientDataJSON` y `attestationObject` en Base64URL. El servidor consume el desafío de forma atómica y verifica la respuesta, el origen esperado, el RP ID, la presencia y la verificación del usuario antes de persistir la clave pública.
4. Consultar las credenciales de la propia cuenta mediante `GET /api/auth/passkeys`. Para revocar una, enviar `{"password":"…"}` a `POST /api/auth/passkeys/{id}/revoke`. Una repetición después de revocar conserva la fecha original.

El listado, la verificación y la revocación devuelven únicamente metadatos de la credencial.

```json
{
  "id": "…",
  "name": "Mi portátil",
  "created_at": "2026-12-23T18:00:00Z",
  "revoked_at": null
}
```

El navegador envía la información de la credencial pública al servidor. La clave privada permanece en el autenticador. La configuración local usa `WEBAUTHN_ORIGIN=http://localhost:5173` y `WEBAUTHN_RP_ID=localhost`. En un despliegue público, configurar un origen HTTPS y RP ID correspondientes al dominio real. [Documentación WebAuthn](https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API) y [verificación con PyWebAuthn](https://duo-labs.github.io/py_webauthn/registration.html).

### Errores y recuperación

| Estado | Significado |
|---|---|
| 400 | Categoría, índice u opción de acertijo inválida, cuenta duplicada, contraseña de registro menor de 15 caracteres, desafío WebAuthn vencido, reutilizado o credencial no verificable. |
| 401 | Credenciales incorrectas, token Bearer inválido, expirado o revocado, o acceso sin autenticación a operaciones personales. |
| 403 | Acceso a una partida o intento de otra cuenta. |
| 404 | Sesión, acertijo, intento, colección, palabra o llave de acceso propia inexistente, o sesión de memoria expirada. |
| 409 | Partida incompleta, conflicto temporal de actualización, intento ya completado con otra respuesta, biblioteca vacía para repasar o credencial WebAuthn duplicada. |
| 422 | Formato de solicitud inválido. El detalle omite los valores de entrada, incluidos datos sensibles. |
| 429 | Límite temporal de intentos de autenticación. La cabecera `Retry-After` indica los segundos de espera. |
| 503 | PostgreSQL o Redis temporalmente no disponibles. |

El cuerpo de los errores de aplicación contiene `detail`. Si una solicitud de movimiento falla, conviene consultar el estado de la partida antes de volver a jugar. Si falla el registro del resultado, puede repetirse `POST /api/scores` con el mismo identificador. Para acertijos se consulta `GET /api/riddles/status/{attempt_id}` tras una respuesta HTTP incierta y se puede reenviar la misma opción cuando el intento permanece pendiente.

## Arquitectura y persistencia

- `app/domain/memory` contiene el catálogo, las entidades y las reglas de memoria.
- `app/application/use_cases` coordina el inicio, comparación, reanudación y registro de resultados mediante los contratos de `app/application/ports`.
- `app/adapters/outbound/redis` implementa las sesiones con actualizaciones optimistas atómicas. `app/adapters/outbound/postgres` implementa la persistencia idempotente y la clasificación con SQLAlchemy.
- Los routers existentes en `app/routes` utilizan los esquemas y dependencias de `app/adapters/inbound/http`.
- Al arrancar, la migración `v001_score_owner` añade una columna nullable con referencia a usuarios en las puntuaciones existentes. Los resultados anteriores se conservan.
- `app/domain/riddles`, los puertos de aplicación y `RiddleGames` definen los casos de uso de acertijos. Las tablas `riddles` y `riddle_attempts` conservan los contenidos y los intentos, y la migración `v002_riddles` incorpora el catálogo inicial sin sobrescribir sus registros.
- El adaptador PostgreSQL bloquea la fila del intento al responder, confirma la selección, corrección y finalización en una única transacción y utiliza el identificador primario del intento para garantizar un único resultado.
- El dominio de vocabulario y sus puertos reutilizan el motor de memoria. Las tablas `vocabulary_collections`, `vocabulary_words` y `saved_words` almacenan el catálogo y la biblioteca personal. La clave primaria conjunta de `saved_words` garantiza la unicidad.
- La migración `v003_vocabulary` incorpora las colecciones iniciales y añade `mode` y `word_ids` a la tabla `scores`. Los resultados anteriores reciben los valores por defecto correspondientes a memoria. Las sesiones antiguas con cartas de la misma etiqueta se pueden seguir recuperando.
- Las cuentas nuevas utilizan PBKDF2 con SHA-256, sal aleatoria y 600.000 iteraciones. La migración idempotente `v005_hash_legacy_passwords` protege las credenciales de las cuentas anteriores durante el arranque. La contraseña de registro requiere al menos 15 caracteres. Las cuentas previas conservan su contraseña vigente.
- Las operaciones de alta, inicio de sesión y confirmación para llaves tienen límites temporales de 60 segundos en Redis. El inicio de sesión admite 10 intentos por correo normalizado y 60 por cliente, el registro 30 por cliente y la confirmación 10 por cuenta. Los límites incluyen intentos correctos e incorrectos. El servidor aplica `Cache-Control: no-store` en la API.
- Los dominios de cuentas y progreso, sus puertos de aplicación y los adaptadores PostgreSQL, Redis y WebAuthn mantienen las reglas independientes de la infraestructura. La migración `v004_progress` incorpora la fecha de finalización nullable y los índices de historial personal.
- La tabla `passkey_credentials` conserva el ID único de credencial, la clave pública, contador de firmas, propietario y fechas de registro y revocación. Redis guarda los desafíos efímeros y los identificadores de sesión revocados.
- Configurar `SECRET_KEY` con un valor aleatorio estable de al menos 32 bytes en el archivo `.env` ignorado por Git. Si falta o es demasiado corto, se usa una clave temporal aleatoria y las sesiones expirarán al reiniciar el backend. La clave local se renovó durante el hito 5 y es necesario iniciar sesión nuevamente.

## Verificación

Desde la carpeta `gameus/`:

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
Get-Content -Raw backend/tests/test_game_flow.py | docker compose exec -T backend python -
Get-Content -Raw backend/tests/test_riddle_flow.py | docker compose exec -T backend python -
Get-Content -Raw backend/tests/test_vocabulary_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_progress_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_security_flow.py | docker compose exec -T backend python -
```

Las pruebas integradas crean cuentas y resultados de prueba en los servicios activos. Comprueban las cinco categorías de memoria, los doce acertijos y las tres colecciones de vocabulario, además de los errores recuperables, la autenticación, la propiedad de partidas e intentos, las respuestas ocultas, la biblioteca personal, las solicitudes concurrentes, los indicadores de progreso, la revocación de sesiones y la propiedad de desafíos WebAuthn.

La [validación del MVP](Validacion_MVP.md) documenta la auditoría de seguridad, accesibilidad, rendimiento y configuración. El [piloto gratuito](Piloto_MVP.md) utiliza el progreso existente para evaluar actividad agregada y un cuestionario voluntario para conocer el interés por Plus.

Para ejecutar las pruebas independientes de infraestructura:

```powershell
cd backend
python -m unittest discover -s tests -p test_memory.py -v
python -m unittest discover -s tests -p test_riddles.py -v
python -m unittest discover -s tests -p test_vocabulary.py -v
python -m unittest discover -s tests -p test_accounts.py -v
python -m unittest discover -s tests -p test_progress.py -v
```
