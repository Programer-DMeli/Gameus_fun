# Gameus — Planificación del MVP

**Estado:** hitos 0 a 6 implementados y verificados en el entorno local. El piloto gratuito está preparado y queda pendiente la participación real. La revisión de avisos residuales de imágenes base precederá a la exposición pública.

## 1. Visión y alcance

Gameus es una plataforma web de microaprendizaje mediante juegos mentales, orientada principalmente a estudiantes universitarios, jóvenes profesionales y adultos curiosos. Su objetivo es ofrecer retos breves que permitan practicar la memoria, resolver acertijos y descubrir palabras nuevas.

Propuesta de valor: **Aprende algo nuevo cada día mientras juegas.**

### Alcance funcional del MVP

| Área | Funcionalidad | Resultado esperado |
|---|---|---|
| Memoria visual | Emparejar cartas de animales, países, palabras en inglés, figuras y frutas. | Completar partidas con movimientos, tiempo y resultado verificables. |
| Acertijos | Resolver retos de lógica, secuencias y deducción con niveles básicos de dificultad. | Recibir una explicación de la solución después de responder. |
| Diccionario dinámico | Asociar palabras con significados mediante cartas de memoria. Explorar, guardar y repasar palabras. | Consultar una definición, ejemplo de uso y palabras guardadas. |
| Mi progreso | Consultar historial, partidas completadas, puntuaciones y palabras aprendidas. | Visualizar estadísticas derivadas de la actividad real del usuario. |

Las cuatro áreas serán accesibles desde la página principal. El usuario podrá experimentar los retos gratuitos como invitado y utilizar una cuenta para conservar su progreso personal. La literatura, las citas verificadas de libros y personajes célebres, la cultura general, los retos diarios y las colecciones avanzadas pertenecen a versiones posteriores a la validación del MVP.

### Punto de partida

Según la inspección del repositorio, existen el frontend React, la API FastAPI, los endpoints de categorías, memoria, autenticación y puntuaciones, así como el almacenamiento de sesiones en Redis y resultados en PostgreSQL. La lógica de juego todavía se encuentra acoplada a `routes/game.py` y el acceso a resultados a `routes/scores.py`. Los módulos de acertijos, diccionario dinámico, progreso personal y el rediseño visual quedan planificados.

El primer hito será conservar y comprobar el flujo actual de memoria antes de extraer sus reglas. La [documentación de correcciones](Documentacion_correcciones.md) registra los ajustes anteriores de Docker, Vite y Nginx.

## 2. Arquitectura técnica

Se adoptará un **monolito modular con arquitectura hexagonal (puertos y adaptadores)** dentro del backend FastAPI. Esta organización permite desarrollar y probar las reglas de los juegos independientemente de HTTP, Redis y PostgreSQL, y facilita incorporar futuros módulos o proveedores.

### Servicios e infraestructura

Se mantendrán los cuatro servicios definidos actualmente en `docker-compose.yml`.

| Servicio | Tecnología y responsabilidad | Acceso |
|---|---|---|
| `frontend` | React + Vite compilados con Node y servidos por Nginx. | `5173:80` (`http://localhost:5173`) |
| `backend` | FastAPI + Uvicorn (Python). Ejecuta casos de uso y expone la API. | `8000:8000` (`http://localhost:8000`) |
| `db` | PostgreSQL 15. Persistencia de usuarios, contenidos, resultados y progreso. | `db:5432`, red interna |
| `redis` | Redis 7. Estado temporal de partidas activas y control de expiración. | `redis:6379`, red interna |

- La red puente `memorygame_net` permite la comunicación por nombre de servicio.
- Los volúmenes `pg_data` y `redis_data` conservan los datos entre recreaciones normales de contenedores.
- Nginx sirve la SPA y reenvía `/api/` a `http://backend:8000`; el navegador consume la API usando rutas relativas con el mismo origen.
- Las dependencias, healthchecks y variables de entorno continúan gestionándose con Compose. Las credenciales reales se configuran fuera de las imágenes y del repositorio.
- Se utiliza un contenedor de backend para el MVP. Un eventual escalado horizontal requeriría probar concurrencia y configurar un balanceador de carga.

```mermaid
flowchart LR
    U[Usuario] --> F[Frontend React / Nginx]
    F -->|/api| B[Backend FastAPI]
    subgraph Backend [Núcleo del backend]
        B --> C[Casos de uso]
        C --> D[Dominio]
        C --> P[Puertos de persistencia]
        R[Adaptador Redis] -. implementa .-> P
        S[Adaptador PostgreSQL] -. implementa .-> P
    end
    R --> REDIS[(Redis)]
    S --> DB[(PostgreSQL)]
```

### Capas, puertos y adaptadores

| Elemento | Responsabilidad | Ejemplos |
|---|---|---|
| Dominio | Entidades y reglas independientes de frameworks. | Carta, Partida, Acertijo, Palabra, Resultado. |
| Aplicación | Coordinar operaciones y definir los contratos con sistemas externos. | Iniciar partida, voltear carta, responder acertijo, guardar palabra, consultar progreso. |
| Puertos de entrada | Operaciones que pueden invocar los adaptadores de entrada. | `start_game`, `flip_card`, `answer_riddle`, `get_progress`. |
| Puertos de salida | Interfaces para acceder a datos y servicios que necesita el caso de uso. | Repositorios de sesiones, contenido, resultados y progreso. |
| Adaptador de entrada | Convertir solicitudes HTTP en llamadas a los casos de uso; validar el formato y traducir errores del dominio a HTTP. | Routers FastAPI, esquemas Pydantic. |
| Adaptadores de salida | Implementar los puertos usando tecnologías concretas. | Redis, SQLAlchemy y PostgreSQL. |
| Composición | Configurar dependencias e inyectar implementaciones. | `main.py`, configuración de entorno y dependencias FastAPI. |

**Regla de dependencias:** el dominio no importa FastAPI, SQLAlchemy ni Redis. La aplicación depende del dominio y de los contratos de los puertos. Los adaptadores implementan esos contratos y conocen las tecnologías externas. Los esquemas HTTP y los modelos ORM permanecen en los adaptadores.

### Estructura de carpetas objetivo

Las nuevas carpetas se crearán a medida que los casos de uso se implementen. Los archivos existentes se migrarán de forma incremental.

```text
gameus/
├─ Planning.md
├─ docker-compose.yml
├─ backend/
│  ├─ app/
│  │  ├─ main.py                  # Composición y registro de routers
│  │  ├─ configs/                 # Variables de entorno
│  │  ├─ domain/
│  │  │  ├─ memory/               # Cartas, partida y reglas
│  │  │  ├─ riddles/              # Acertijos, respuestas y validación
│  │  │  ├─ vocabulary/           # Palabras y asociaciones
│  │  │  └─ progress/             # Resultados y reglas de progreso
│  │  ├─ application/
│  │  │  ├─ use_cases/            # Operaciones por funcionalidad
│  │  │  └─ ports/                # Contratos para repositorios
│  │  └─ adapters/
│  │     ├─ inbound/http/         # Routers y esquemas FastAPI
│  │     └─ outbound/
│  │        ├─ postgres/         # Modelos ORM, sesión y repositorios
│  │        └─ redis/            # Repositorio de sesiones de juego
│  ├─ requirements.txt
│  └─ Dockerfile
├─ frontend/
│  ├─ src/
│  │  ├─ assets/                 # Portadas originales y estilos
│  │  ├─ components/             # Navegación, tarjetas y componentes UI
│  │  ├─ pages/                  # Inicio, memoria, acertijos, diccionario, progreso
│  │  └─ App.jsx                 # Enrutamiento
│  ├─ index.html
│  ├─ vite.config.js
│  ├─ nginx.conf
│  └─ Dockerfile
└─ .env.example                  # Configuración de ejemplo, sin secretos
```

El primer corte vertical será `VoltearCarta`: el router valida la solicitud, el caso de uso recupera la partida mediante un puerto, el dominio aplica la regla de emparejamiento, el repositorio Redis persiste el cambio y el adaptador HTTP devuelve el estado público. Se conservarán las rutas existentes durante la migración; cualquier cambio deliberado en el contrato se coordinará con React.

### Datos y consistencia

- PostgreSQL será la fuente persistente de usuarios, catálogo de contenidos, palabras guardadas, acertijos y resultados. Se incorporarán migraciones versionadas al ampliar el modelo actual `Score`, preservando los registros existentes.
- Redis gestionará las partidas activas mediante `gameus:session:<session_id>`, con un TTL inicial de 24 horas. La sesión incluirá cartas, dueño (usuario o invitado), estado, movimientos, tiempos de inicio y finalización y momento de ocultación.
- El backend generará las barajas con parejas válidas y calculará el tiempo y la puntuación. Se devolverá `label` únicamente para cartas reveladas o emparejadas; las soluciones de acertijos se mostrarán después de responder.
- Las actualizaciones de sesiones serán atómicas frente a clics simultáneos. Los resultados completados tendrán una clave única de partida o intento y un registro idempotente en PostgreSQL, para que repetir una solicitud tras un error de red no duplique el progreso.
- El progreso personal utilizará el identificador autenticado del usuario. El cliente no podrá elegir un identificador de otro usuario ni establecer sus propios movimientos, tiempos o puntuaciones.

## 3. Contratos y flujos del MVP

Las solicitudes se realizarán desde el frontend mediante rutas relativas `/api/`. Los contratos actuales se confirman en Swagger (`http://localhost:8000/docs`) antes de extraer los casos de uso. Los endpoints nuevos incluidos debajo son propuestas.

| Método | Endpoint | Estado | Responsabilidad |
|---|---|---|---|
| GET | `/api/categories` | Existente | Listar categorías de memoria. |
| GET | `/api/categories/{category}` | Existente | Consultar los contenidos de una categoría. |
| POST | `/api/game/start` | Implementado, ampliado | Crear una sesión con `category` y modo opcional `vocabulary`. Por defecto utiliza el modo de memoria visual. |
| POST | `/api/game/flip` | Existente | Recibir `session_id` e `index` y devolver el estado público actualizado. |
| GET | `/api/game/status/{session_id}` | Existente | Consultar y recuperar sesión activa. |
| POST | `/api/scores` | Existente, por reforzar | Registrar un resultado final a partir de la sesión verificada. Asociarlo al usuario autenticado cuando corresponda. |
| GET | `/api/scores/{category}` | Existente | Consultar la clasificación de memoria por categoría. |
| POST | `/api/auth/register`, `/api/auth/login` | Existentes | Alta y acceso a la cuenta. |
| GET | `/api/auth/me` | Implementado, ampliado | Consultar la identidad de la sesión, incluido el ID estable de cuenta. |
| POST | `/api/auth/logout` | Implementado | Revocar la sesión JWT actual. |
| GET | `/api/auth/passkeys` | Implementado | Consultar las llaves de acceso propias. |
| POST | `/api/auth/passkeys/options`, `/api/auth/passkeys/verify` | Implementados | Iniciar y verificar el registro WebAuthn de una credencial. |
| POST | `/api/auth/passkeys/{id}/revoke` | Implementado | Revocar una llave propia previa confirmación de contraseña. |
| GET | `/api/riddles` | Implementado | Listar el catálogo y filtrar por tema y dificultad. |
| POST | `/api/riddles/start` | Implementado | Entregar un acertijo y crear un intento sin revelar la respuesta. |
| POST | `/api/riddles/answer` | Implementado | Validar respuesta, mostrar explicación y registrar el intento completado. |
| GET | `/api/riddles/status/{attempt_id}` | Implementado | Recuperar un intento pendiente o su respuesta definitiva. |
| GET | `/api/vocabulary/collections` | Implementado | Consultar colecciones de palabras por lengua y nivel. |
| GET | `/api/vocabulary/collections/{collection_id}` | Implementado | Explorar las palabras de una colección. |
| GET | `/api/vocabulary/words/{word_id}` | Implementado | Consultar la ficha, definición y ejemplo de una palabra. |
| GET / POST | `/api/vocabulary/saved` | Implementado | Consultar o guardar palabras de la cuenta autenticada. |
| DELETE | `/api/vocabulary/saved/{word_id}` | Implementado | Quitar una palabra de la biblioteca personal. |
| GET | `/api/progress/me` | Implementado | Consultar estadísticas, historial paginado, mejores marcas y palabras de la cuenta. |

### Flujos principales

1. **Memoria visual.** Seleccionar categoría y comenzar con una baraja de 6 parejas. Voltear dos cartas, contabilizar un intento, mantener visibles las coincidencias y cerrar las incorrectas después de un breve intervalo (aprox. un segundo). Bloquear nuevos movimientos durante la comparación. Al completar, guardar el resultado y mostrar la pantalla de victoria. Añadir más parejas por dificultad cuando existan suficientes elementos distintos por categoría.
2. **Acertijos.** Seleccionar un reto, responder y recibir retroalimentación con una explicación. Los contenidos estarán clasificados por temas de lógica, patrones, secuencias y deducción.
3. **Diccionario dinámico.** Reutilizar el motor de memoria con parejas semánticas mediante un identificador de pareja interno (p. ej., «Efímero» y «Que dura poco tiempo»). Mostrar la ficha explicativa después del acierto y permitir guardarla para repaso. El catálogo inicial será curado por categoría y nivel, comenzando con español y el contenido básico de inglés ya disponible.
4. **Mi progreso.** Consultar partidas e intentos completados, mejores resultados, palabras estudiadas y guardadas por el usuario. Los indicadores de progreso se calcularán a partir de registros persistidos; los estados vacíos mostrarán instrucciones para comenzar.

## 4. Propuesta visual aprobada

La interfaz se dirige a un público general con una estética sobria y moderna. Se mantienen las tarjetas ilustradas del catálogo, la tipografía consistente y el fondo de conexiones neuronales.

| Elemento | Especificación de diseño |
|---|---|
| Fondo claro | Degradado continuo y desaturado de morado `#A9A1B9` a turquesa `#84B7B8`. Líneas angulares abiertas y pequeños nodos de bajo contraste, inspirados en conexiones neuronales. |
| Fondo oscuro | Variante propuesta de violeta profundo a azul petróleo, con texto claro y conexiones tenues. Ambos temas deberán verificarse en cuanto a contraste. |
| Tipografía | Nunito Sans en toda la interfaz, con pesos diferenciados para títulos, controles y texto. |
| Cabecera | Logotipo Gameus a la izquierda, navegación central encapsulada y selector de tema a la derecha. |
| Navegación superior | Cápsula con contorno fino, esquinas completamente redondeadas y fondo semitransparente. Opciones **Inicio · Memoria · Acertijos · Diccionario · Progreso**. El indicador activo se desliza suavemente al panel correspondiente (aprox. 200 ms), con estado actual y foco visibles. |
| Inicio | Título **Juega y aprende**. Subtítulo “Elige un reto y descubre algo nuevo cada día”. Cuatro tarjetas iguales: Memoria visual, Acertijos, Diccionario dinámico y Mi progreso. |
| Tarjetas | Portada amplia de aspecto realista, generada originalmente con ImageGen; panel inferior neutro con título, descripción breve y flecha. Bordes de 16–24 px, contorno fino y sombras sutiles. |
| Adaptación | Cuatro columnas en pantallas anchas; dos en tablet y una o dos en móvil según el espacio disponible. La navegación se adapta sin desbordar la pantalla. |

El acceso a cada panel funcionará tanto desde la tarjeta de inicio como desde el enlace de la cápsula. Los paneles tendrán rutas navegables (`/`, `/memoria`, `/acertijos`, `/diccionario` y `/progreso`); se conservará `/game` para la partida de memoria existente.

**Recompensa visual:** durante la actividad, las conexiones del fondo permanecen discretas. Cuando el backend confirma una partida o un reto completado, se ilumina suavemente un grupo de ramas y nodos en morado y turquesa durante aproximadamente dos segundos y luego vuelve al estado inicial. El resultado se comunica también mediante texto y un estado de éxito. Con movimiento reducido, se mostrará un cambio estático de color sin animación. El efecto representa el progreso del jugador de forma simbólica.

### Modern Web Guidance

| Área | Criterios de implementación |
|---|---|
| Accesibilidad | Controles nativos, foco visible (`:focus-visible`), Tab y Enter/Espacio para jugar, `aria-current` en navegación, gestión del foco al cambiar de panel o cerrar un diálogo, `<dialog>` modal o fondo `inert`, movimiento reducido, etiquetas y errores accesibles (`aria-invalid`, `aria-describedby`), contraste conforme a WCAG 2.2 AA. Los avisos de acierto y finalización se anuncian sin anunciar continuamente el temporizador. |
| Experiencia de usuario | Estados de carga, vacío, error y reintento; transiciones suaves entre paneles y diálogos; interacción táctil amplia; gestos de desplazamiento como opción adicional a controles accesibles; temas claro, oscuro y preferencia del sistema. |
| Rendimiento | Optimizar portadas ImageGen en WebP/AVIF, servir tamaños adecuados, definir dimensiones o `aspect-ratio` de las imágenes para prevenir saltos de diseño, cargar imágenes fuera de pantalla bajo demanda, usar `content-visibility` en catálogos largos cuando aporte valor y dividir tareas costosas del hilo principal sin bloquear los controles. Evitar redibujados innecesarios del tablero durante el temporizador. |
| Seguridad | Mostrar contenido textual mediante JSX y sanitizar cualquier HTML enriquecido necesario. Configurar CSP restrictiva en Nginx, validarla inicialmente en modo Report-Only y aplicarla una vez comprobada. Validar entradas y accesos en FastAPI, proteger sesiones, mantener secretos fuera del código, usar HTTPS en despliegue público. Preparar la integración con WebAuthn/passkeys para registrar, consultar y revocar credenciales de acceso de manera segura antes de ofrecer autenticación mediante llaves de acceso. |

## 5. Modelo freemium

Gameus tendrá una modalidad gratuita suficiente para experimentar sus cuatro áreas y una modalidad **Gameus Plus** que se ofrecerá una vez validado el interés por funciones adicionales.

| Funcionalidad | Free (MVP) | Plus (propuesta posterior) |
|---|---|---|
| Memoria visual y acertijos | Juegos básicos completos. | Más retos, niveles y colecciones. |
| Diccionario dinámico | Colecciones iniciales, fichas y palabras guardadas. | Colecciones especializadas y tarjetas personalizadas. |
| Progreso | Historial y estadísticas generales de la cuenta. | Estadísticas detalladas y plan de repaso personalizado. |

El MVP no realizará cobros: todos sus contenidos definidos serán gratuitos. Se medirá el uso recurrente, la finalización de retos y el interés por funciones Plus. Los precios y la pasarela de pago se decidirán después de esa validación. Al implementar la suscripción, el backend verificará la titularidad y vigencia del plan para autorizar contenido exclusivo; los datos de tarjeta serán gestionados por un proveedor de pagos y se verificará la confirmación de los pagos en el servidor. La publicidad y las licencias educativas se evaluarán en fases posteriores.

## 6. Hoja de ruta de implementación

| Hito | Actividades | Criterio de aceptación |
|---|---|---|
| **0. Consolidar la base actual** | Verificar Compose y healthchecks; comprobar memoria, autenticación y puntuaciones; documentar el contrato HTTP. | Se completa una partida de cada categoría existente, con puntuación persistida y errores recuperables. |
| **1. Introducir arquitectura hexagonal** | Extraer entidades y reglas de memoria de `routes/game.py`; crear casos de uso y puertos; adaptar Redis y PostgreSQL; inyectar dependencias. Separar la lógica de registro de resultados de `routes/scores.py`. | Casos de uso de inicio, comparación, finalización, reanudación y puntuación verificables con repositorios en memoria y con adaptadores reales. API existente y datos preservados. |
| **2. Rediseñar la experiencia** | Implementar tema compartido, fondo de conexiones, cápsula de navegación, rutas y las cuatro tarjetas principales. Adaptar memoria y categorías; crear componentes accesibles y estados de carga/error. | Inicio responsivo, navegación por teclado, tema claro/oscuro y partida completa con retroalimentación visual amigable. |
| **3. Acertijos** | Incorporar dominio, casos de uso, repositorio de contenidos y endpoints; preparar un catálogo inicial de retos y explicaciones. | Un usuario puede resolver un reto, conocer la solución y registrar un intento válido una sola vez. |
| **4. Diccionario dinámico** | Crear colecciones, palabras, definiciones y ejemplos; reutilizar el emparejamiento por `pair_id`; implementar exploración, guardado y repaso básico. | El usuario empareja una palabra con su significado, accede a la ficha y encuentra la palabra guardada en su cuenta. |
| **5. Progreso y cuentas** | Consolidar autenticación e identidad de resultados, migrar datos, agregar consultas y panel personal. Preparar la administración segura de passkeys según el alcance de la futura autenticación pública. | Cada usuario visualiza sus propios resultados y palabras; los reintentos no duplican datos y el invitado recibe su resultado de partida. |
| **6. Validación del MVP** | Revisar Modern Web Guidance, seguridad, rendimiento, tiempos de carga y errores; ejecutar pruebas integradas en Compose; documentar configuración y empezar una prueba con usuarios. | Las cuatro áreas funcionan de extremo a extremo en los cuatro servicios existentes y la aplicación puede evaluarse gratuitamente. |

### Avance de los hitos 0 y 1

La implementación de memoria utiliza el dominio, los casos de uso y los puertos de persistencia definidos en la arquitectura. Las rutas originales conservan su propósito y los campos públicos. Las nuevas partidas contienen seis parejas, con el valor de las cartas ocultas en `null`. Las sesiones y las puntuaciones anteriores conservan sus identificadores y datos.

El [contrato HTTP](Contrato_HTTP.md) documenta las solicitudes, respuestas, estados de error, autenticación, migración y comandos de prueba de esta primera entrega.

- [x] Hito 0. Compose, los cuatro healthchecks, el acceso al frontend y a Swagger, la autenticación y las partidas de todas las categorías se comprobaron con los servicios en ejecución.
- [x] Hito 1. Las pruebas de dominio y casos de uso con repositorios en memoria y las pruebas con Redis y PostgreSQL reales finalizaron correctamente. Se comprobó la reanudación de una partida anterior y la migración con datos existentes.

### Avance del hito 2

- [x] Inicio responsive con degradado morado/turquesa, conexiones neuronales, tipografía Nunito Sans alojada localmente y cuatro tarjetas ilustradas.
- [x] Navegación mediante cápsula con indicador de 200 ms, rutas independientes y acceso desde las tarjetas. El modo claro, el oscuro y la preferencia del sistema se conservan entre visitas.
- [x] Selector de categorías conectado a la API, tablero accesible, contador de movimientos, tiempo, parejas encontradas, estados de carga/error y opción de reintento.
- [x] Partida completa con puntuación persistida y recompensa visual de dos segundos tras confirmación del backend. La versión con movimiento reducido utiliza un cambio de color estático.
- [x] Rutas de Acertijos, Diccionario dinámico y Mi progreso disponibles con su presentación y estado de preparación para los hitos 3, 4 y 5.
- [x] Compilación de Vite y publicación con Nginx. CSP comprobada inicialmente en modo Report-Only y posteriormente aplicada en la versión servida por Docker.

Las portadas originales se generaron con ImageGen y se optimizaron en WebP de 768 × 576 px dentro de `frontend/src/assets/covers/` (134 KB en conjunto). Se usó fotografía editorial de estudio de objetos físicos, luz natural, composición centrada, fondo desaturado, sombras realistas y ausencia de texto de interfaz o logotipos.

| Archivo | Motivo de generación |
|---|---|
| `memoria.webp` | Cartas físicas de memoria con parejas de animales y figuras, en lavanda y marfil. |
| `acertijos.webp` | Cubo de piezas de madera y piedra entrelazadas, en azul desaturado y beige cálido. |
| `diccionario.webp` | Diccionario abierto, lupa y bloques de letras, en verde salvia y crema. |
| `progreso.webp` | Escalera de bloques de madera, estrella y dial, en turquesa y tonos neutros cálidos. |

**Comprobación del hito 2.** El frontend se verificó en Edge con Playwright, usando anchos de 320, 390, 420, 768, 1024 y 1440 px. Se comprobaron las rutas y los temas, la navegación por teclado, el foco de los diálogos, una partida completa con reanudación y recuperación de errores, la interacción táctil y la persistencia de la puntuación. Las pruebas automáticas de axe-core en las seis rutas y ambos temas no detectaron infracciones de las reglas WCAG evaluadas. El contraste de los textos sobre los extremos del degradado se comprobó por cálculo, porque la herramienta requería revisión manual de esos fondos.

La auditoría de npm detectó cuatro avisos en dependencias anteriores del frontend (Vite, esbuild y React Router). Su revisión corresponde a la validación de seguridad del MVP.

### Avance del hito 3

- [x] Catálogo inicial de doce acertijos en español, repartidos entre lógica, patrones, secuencias y deducción, con los niveles básico e intermedio.
- [x] Dominio de acertijos e intentos, casos de uso, puertos de repositorio e inyección de los adaptadores PostgreSQL y HTTP.
- [x] Persistencia de contenidos e intentos en PostgreSQL. La migración `v002_riddles` carga el catálogo una sola vez por identificador. Los intentos guardan identidad autenticada cuando corresponde, opción seleccionada, corrección y tiempos.
- [x] Validación atómica de respuestas. La explicación y la opción correcta se revelan únicamente al completar. Las respuestas repetidas recuperan el resultado, y el cambio de respuesta de un intento ya completado produce un conflicto.
- [x] Módulo `/acertijos` con catálogo filtrable, selector de respuesta accesible, explicación, reanudación, recuperación ante errores y recompensa neuronal de finalización.

El [contrato HTTP](Contrato_HTTP.md) incluye las operaciones de acertijos y la recuperación de intentos. La interfaz permite resolver retos como invitado. Los endpoints también aceptan la identidad JWT de las cuentas existentes para conservar su actividad de manera vinculada al usuario.

**Comprobación del hito 3.** Pasaron cuatro pruebas de dominio y aplicación con repositorios en memoria, tres pruebas integradas de acertijos contra PostgreSQL y las pruebas de regresión de memoria. Se comprobó en Edge con Playwright la resolución correcta e incorrecta, los filtros, la reanudación, el foco por teclado, la interacción táctil y la recuperación cuando una respuesta se guardó pero el cliente perdió la conexión. Las comprobaciones de axe-core de las pantallas de acertijos en los temas disponibles no detectaron infracciones de las reglas ejecutadas. La comprobación automática del contraste sobre fondos degradados requiere revisión manual, como en el hito 2.

### Avance del hito 4

- [x] Tres colecciones iniciales y dieciocho palabras curadas con significado, definición y ejemplo. Dos colecciones están en español y una reúne vocabulario básico de inglés.
- [x] Dominio de palabras y colecciones, casos de uso, puertos y adaptadores PostgreSQL e HTTP independientes.
- [x] Modo de vocabulario del motor de memoria. Las cartas se emparejan por `pair_id` interno y la ficha del término aparece al confirmar la pareja.
- [x] Exploración de colecciones, guardado y eliminación de palabras mediante una cuenta JWT, y repaso de hasta seis parejas guardadas.
- [x] Resultados persistidos por sesión, con modalidad y palabras aprendidas verificables. La migración `v003_vocabulary` incorpora el catálogo y los campos de resultado preservando las puntuaciones previas.

La interfaz del diccionario reutiliza el tema compartido, el tablero y la recompensa neuronal, e incluye acceso y registro de cuenta desde la biblioteca personal. Las partidas de colecciones están disponibles para invitados. Las palabras guardadas y el repaso personal requieren autenticación. Las partidas iniciadas como invitado conservan esa identidad aunque su jugador se autentique para guardar una palabra.

El [contrato HTTP](Contrato_HTTP.md) documenta las operaciones de exploración, práctica y biblioteca, así como el registro de palabras aprendidas en las puntuaciones.

**Comprobación del hito 4.** Pasaron tres pruebas de dominio y aplicación del vocabulario, dos pruebas integradas de diccionario contra Redis y PostgreSQL, y las pruebas de regresión de memoria y acertijos. Se comprobó la migración repetible del catálogo y la conservación de los datos existentes. En Edge con Playwright se completó una partida semántica, se recuperó tras recargar la página, se consultó una ficha y se guardó la palabra después de registrar una cuenta. También se verificaron el repaso autenticado, la persistencia al cerrar e iniciar sesión, la eliminación de palabras, la interacción táctil y la adaptación desde 320 hasta 1440 px. Las comprobaciones de axe-core de las pantallas probadas finalizaron sin infracciones de las reglas ejecutadas, con el contraste sobre degradados sujeto a revisión manual.

### Avance del hito 5

- [x] Autenticación compartida desde la cabecera y los módulos. Las partidas e intentos nuevos se vinculan al ID estable de la cuenta autenticada y las sesiones iniciadas como invitado conservan su identidad hasta finalizar.
- [x] Dominio de cuentas y progreso, casos de uso, puertos y adaptadores HTTP, PostgreSQL, Redis y seguridad. El historial y las estadísticas se calculan a partir de resultados persistidos, con acceso limitado a su propietario.
- [x] Historial paginado de partidas e intentos completados, mejores marcas por modalidad y categoría, tiempo de práctica, porcentaje de aciertos y palabras aprendidas sin duplicados y guardadas.
- [x] Panel `/progreso` con estados de invitado, carga, error y cuenta sin actividad. Comparte el diseño visual, los temas y la adaptación responsive de Gameus.
- [x] Migración `v004_progress` con fecha de finalización nullable e índices de historial. Las puntuaciones antiguas conservan sus datos y muestran fecha no registrada cuando corresponde.
- [x] Registro WebAuthn, listado y revocación de llaves de acceso propias. El registro utiliza contraseña de confirmación, un desafío de cinco minutos ligado a la cuenta y sesión JWT, y verificación del origen, RP ID y respuesta del autenticador. El acceso mediante passkeys pertenece a la futura autenticación pública.

El cierre de sesión revoca el JWT en Redis hasta su expiración. La configuración local utiliza una clave aleatoria de al menos 32 bytes fuera de Git. Durante este hito se sustituyó la clave local anterior y los usuarios deben iniciar sesión nuevamente. Las cuentas, los resultados y las bibliotecas permanecen en PostgreSQL.

El [contrato HTTP](Contrato_HTTP.md) incluye las nuevas consultas, sesiones y operaciones WebAuthn.

**Comprobación del hito 5.** Pasaron las cuatro pruebas independientes de cuentas y progreso, las dos pruebas integradas del hito y las regresiones de memoria, acertijos y vocabulario. En Edge con Playwright se verificaron la actividad de invitado y autenticada, las estadísticas, el aislamiento entre cuentas, la revocación de JWT, el historial persistido, el estado de error y reintento, los temas y la adaptación desde 320 hasta 1440 px. Se registró y revocó una llave WebAuthn mediante un autenticador virtual con verificación de usuario. Axe-core no detectó infracciones en las reglas ejecutadas, con los fondos degradados sujetos a comprobación manual de contraste.

### Avance del hito 6

- [x] Pruebas de regresión de los cuatro módulos y de la autenticación compartida, incluidas operaciones simultáneas, reanudación, persistencia, aislamiento personal y recuperación de errores.
- [x] Auditoría de dependencias y actualización a Vite 8, React Router 7 y Node 24 en la compilación. Las auditorías npm y pip-audit finalizaron sin vulnerabilidades conocidas en los paquetes comprobados.
- [x] Protección de las contraseñas anteriores mediante la migración idempotente `v005_hash_legacy_passwords`, contraseña mínima de 15 caracteres para nuevas cuentas, limitación de intentos de autenticación, respuestas de validación sin valores sensibles y cabeceras HTTP de protección.
- [x] Verificación de teclado, táctil, temas, foco y movimiento reducido. Auditoría axe-core de seis rutas en ambos temas, con revisión de las relaciones de contraste de los textos y controles.
- [x] Rendimiento medido en Edge con caché fría. En las rutas móviles emuladas, LCP máximo de 2,02 s y CLS inferior a 0,01 sobre las imágenes finales. API local con p95 de 13,9 ms o menos en las consultas evaluadas.
- [x] Configuración reproducible con los cuatro servicios Compose, pruebas y procedimiento local documentados en [Validacion_MVP.md](Validacion_MVP.md).
- [x] [Piloto gratuito](Piloto_MVP.md) con tareas, cuestionario voluntario e indicadores agregados de actividad y retorno comprobados.
- [ ] Recoger observaciones de participantes reales y sus respuestas durante el piloto.

La prueba técnica cubre los criterios funcionales del MVP. Las 28 pruebas unitarias e integradas pasaron y se verificó la persistencia de sesiones, resultados y revocación tras recrear servicios y reiniciar PostgreSQL. Se aplicaron parches disponibles en las imágenes Nginx y Redis. Los avisos residuales de paquetes de las imágenes base se registran en el informe de validación. Las mediciones de recurrencia e interés por Plus comenzarán con la participación real.

### Verificación funcional

- [x] El frontend genera su compilación de Vite y Nginx la sirve en `http://localhost:5173`.
- [x] FastAPI responde en `/health` y Swagger en `http://localhost:8000/docs`.
- [x] La lógica de dominio se prueba de forma independiente de FastAPI, PostgreSQL y Redis.
- [x] Las cartas ocultas y respuestas de acertijos no revelan la solución antes de tiempo; se gestionan solicitudes repetidas, inválidas o simultáneas.
- [x] Las cuatro funcionalidades están disponibles en la navegación y tienen estados de carga, error y vacío definidos.
- [x] Los volúmenes almacenan correctamente resultados y sesiones; las partidas activas se pueden reanudar durante el TTL.
- [x] PostgreSQL conserva el resultado una sola vez por intento o sesión completada y el progreso coincide con los datos guardados.
- [x] Se puede jugar con teclado y táctil; están disponibles los temas, el foco visible y el movimiento reducido.
- [x] El MVP funciona gratuitamente. Se puede medir el uso recurrente y el interés por el futuro plan Plus sin comprometer los datos personales.

### Comandos de comprobación con Docker Compose

Ejecutar desde la carpeta `gameus/`, donde reside `docker-compose.yml`.

```powershell
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs --tail 50 frontend backend
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:5173/api/categories
```

Para verificar persistencia, realizar una partida y consultar el resultado registrado con el adaptador de PostgreSQL o a través de la API. Al detener el entorno, `docker compose down` conserva los volúmenes.

## 7. Objetivos de aprendizaje y evolución

- Dominar la construcción de imágenes, redes, healthchecks, variables de entorno y volúmenes en Docker Compose.
- Diseñar casos de uso independientes de la infraestructura con puertos y adaptadores y probar su integración.
- Integrar experiencias de usuario accesibles con React, Vite y una API HTTP FastAPI.
- Practicar la persistencia, la consistencia de sesiones y el diseño de contenidos educativos reutilizables.
- Validar el valor del producto mediante el uso real antes de invertir en contenido Plus, pagos o servicios adicionales.

### Referencias técnicas

- [Arquitectura hexagonal — Alistair Cockburn](https://alistair.cockburn.us/hexagonal-architecture).
- [Docker Compose — modelo de aplicaciones](https://docs.docker.com/compose/intro/compose-application-model/).
- [MDN — compatibilidad con movimiento reducido](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Using_for_accessibility), [content-visibility](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/content-visibility), [CSP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP) y [WebAuthn](https://developer.mozilla.org/en-US/docs/Web/API/Web_Authentication_API).
