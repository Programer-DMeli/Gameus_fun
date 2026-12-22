# Planning.md - Orquestación de Servicios con Docker Compose

## 1. Descripción Breve del Proyecto

**Gameus** es una aplicación web que prueba la memoria del jugador mostrando una cuadrícula de cartas con imágenes ocultas. El juego admite varias categorías:

- **Animales**
- **Países**
- **Palabras en inglés**
- **Figuras geométricas**
- **Frutas**

El frontend está construido con **React + Vite** y consume un backend **FastAPI**. El backend almacena el estado del juego, puntuaciones y datos de categoría en una base de datos **PostgreSQL** y usa **Redis** para almacenar en caché solicitudes frecuentes (por ejemplo, listas de categorías, sesiones de juego activas). Todos los componentes se containerizan con Docker y se orquestan mediante **Docker Compose** para demostrar la comunicación entre servicios, redes y gestión de volúmenes.

---

## 2. Arquitectura

```
+----------------------+       +----------------------+       +----------------------+
|  React (Vite) Front  | <-->  |  FastAPI Backend     | <-->  |  PostgreSQL Database   |
|  (puerto 5173)       | HTTP  | (puerto 8000)        | JSON  | (puerto 5432)          |
+----------------------+       +----------------------+       +----------------------+
          ^                           ^                           ^
          |                           |                           |
          |                           |                           |
          +---------------------------+---------------------------+
                                \              / |
                                 \            /  |
                                  \          /   |
                                   \        /    |
                                    \      /     |
                                     \    /      |
                                      \  /       |
                                       \|        |
                                    +-------+    |
                                    |  Redis   | <--- Cache (puerto 6379)
                                    +-------+
```

### Servicios

| Servicio | Rol | Puerto Expuesto | Dependencias |
|----------|-----|-----------------|--------------|
| `frontend` | Interfaz de React Vite | 5173 (host) | - |
| `backend` | Aplicación FastAPI | 8000 (interno) | `db`, `redis` |
| `db` | PostgreSQL | 5432 (interno) | - |
| `redis` | Redis cache | 6379 (interno) | - |

### Redes

- Todos los servicios pertenecen a una red puente definida por el usuario llamada `memorygame_net`.
- Los contenedores descubren los demás por **nombre de servicio** como hostname (por ejemplo, el `backend` puede alcanzar `db` en `db:5432` y `redis` en `redis:6379`).
- El frontend accede al backend mediante `http://backend:8000` (o mediante el puerto mapeado en el host si se usa hot‑reload).
- Volúmenes:
  - `pg_data` para persistencia de datos de PostgreSQL.
  - `redis_data` para persistencia de Redis (opcional, según el caso).

---

## 3. Requerimientos Funcionales

| ID | Requerimiento |
|----|---------------|
| **FR‑01** | El frontend debe mostrar una cuadrícula de cartas perteneciente a una categoría seleccionada. |
| **FR‑02** | El usuario puede voltear dos cartas a la vez; si coinciden, permanecen abiertas, de lo contrario se voltean nuevamente. |
| **FR‑03** | Las categorías son: Animales, Países, Palabras en inglés, Figuras geométricas, Frutas. |
| **FR‑04** | El backend debe proporcionar una API para obtener una lista de palabras/imágenes de una categoría dada. |
| **FR‑05** | El backend debe llevar el estado del juego (cartas volteadas, movimientos, temporizador) por sesión de usuario. Redis se usa para caché del estado activo. |
| **FR‑06** | Los jugadores pueden registrarse/iniciar sesión (simple memoria o respaldo en BD). |
| **FR‑07** | Al finalizar una partida, la puntuación (movimientos, tiempo) se guarda en PostgreSQL. |
| **FR‑08** | La API debe estar documentada (OpenAPI/Swagger en `/docs`). |
| **FR‑09** | CORS habilitado para el origen de la aplicación React (p. ej. `http://localhost:5173`). |
| **FR‑10** | El sistema debe manejar gracefulmente la reconexión y reanudar una sesión usando el estado en caché. |

---

## 4. Puntos de la API (FastAPI)

A continuación se muestra el conjunto básico de endpoints. Todas las rutas están prefijadas con `/api`.

| Método | Ruta | Descripción | Cuerpo de Solicitud | Respuesta |
|--------|------|-------------|----------------------|-----------|
| **GET** | `/api/categories` | Listar todas las categorías disponibles. | – | `List[str]` |
| **GET** | `/api/categories/{category}` | Obtener la lista de palabras/imágenes de una categoría. | – | `List[str]` |
| **POST** | `/api/game/start` | Iniciar una nueva sesión de juego (categoría elegida). | `{ "category": "animales" }` | `{ "session_id": "uuid", "grid_size": 4, "cards": [...] }` |
| **POST** | `/api/game/flip` | Voltear una carta en el índice dado. | `{ "session_id": "uuid", "index": 2 }` | `{ "card_state": "open"/"closed", "matched": bool }` |
| **GET** | `/api/game/status/{session_id}` | Obtener el estado actual de la sesión. | – | `{ "exposed": [...], "moves": 0, "time_elapsed": 0 }` |
| **POST** | `/api/score` | Enviar la puntuación final después de una partida. | `{ "session_id": "uuid", "moves": 12, "time_seconds": 45, "user": "opcional" }` | `{ "id": 1, "score": ... }` |
| **GET** | `/api/scores/{category}` | (Opcional) Tabla de clasificación para una categoría. | – | `List[Dict]` |

**OpenAPI/Swagger**: `http://localhost:8000/docs` (generado automáticamente por FastAPI).

---

## 5. Planificación del Despliegue con Docker

### 5.1. Resumen de `docker-compose.yml`

```yaml
version: "3.9"

services:
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://backend:8000/api   # apunta al backend por nombre de servicio
    depends_on:
      - backend
    networks:
      - memorygame_net

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/memorygame
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    networks:
      - memorygame_net

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=memorygame
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - pg_data:/var/lib/postgresql/data
    networks:
      - memorygame_net

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    networks:
      - memorygame_net

volumes:
  pg_data:
  redis_data:

networks:
  memorygame_net:
    driver: bridge
```

### 5.2. Construcción de Imágenes

- **Dockerfile del Frontend**: Usar imagen base `node`, construir la app con `vite`, servir archivos estáticos con `nginx` o `serve`. Exponer el puerto 5173 (o 80 dentro del contenedor, mapeado a 5173 en el host).
- **Dockerfile del Backend**: Usar `python:3.12-slim`, instalar dependencias (`requirements.txt`), copiar la app, ejecutar `uvicorn app.main:app --host 0.0.0.0 --port 8000`.

### 5.3. Comunicación entre Servicios

- **Backend → Base de datos**: Usa SQLAlchemy (o `psycopg2`) con `DATABASE_URL` apuntando a `db:5432`. El DNS de Docker resuelve `db` a la IP interna del contenedor.
- **Backend → Redis**: Usa `redis-py` con `REDIS_URL=redis://redis:6379/0`. Misma resolución DNS.
- **Frontend → Backend**: El servidor de desarrollo Vite hace proxy de `http://localhost:5173` → `backend:8000` al ejecutarse dentro de Docker, o usa el puerto mapeado del host `8000`. En producción, la variable `VITE_API_URL` se establece en `http://backend:8000`.
- **Acceso externo opcional**: Los puertos `5173` y `8000` se mapean al host para pruebas; en un escenario puramente container‑a‑container, el mapeo no es necesario.

### 5.4. UnSolo Contenedor vs Varios Contenedores del Backend

| Aspecto | Backend en un solo contenedor (un proceso por contenedor) | Varios contenedores a partir de la misma imagen del backend |
|---------|-----------------------------------------------------------|--------------------------------------------------------------|
| **Simplicidad** | Más fácil de configurar; una sola entrada en `docker-compose.yml`. | Más componentes, pero refleja el pensamiento de micro‑servicios. |
| **Escalabilidad** | Escalado horizontal requiere replicas y un balanceador (ej. Traefik, Nginx). | Se puede escalar con `docker compose up --scale backend=3`. Cada réplica está aislada pero comparte la misma red y almacenes de datos. |
| **Aislamiento de recursos** | Todo el código del backend, APIs y workers en un solo proceso; más fácil limitar recursos con `deploy.resources.limits`. | Permite dividir preocupaciones en contenedores separados (p. ej., `backend-api`, `backend-workers`), cada uno con su propia imagen derivada de la base, mejorando modularidad. |
| **Iteración en desarrollo** | Reconstrucción más rápida con `docker compose up`; hot‑reload puede.attacharse al contenedor único. | Requiere reconstruir la imagen y reiniciar todas las réplicas; un poco más lento pero fomenta pipelines CI separados por sub‑servicio. |
| **Cuándo elegir** | Aprendizaje de orquestación básica, aplicaciones medianas, prototipado rápido. | Cuando se quiere practicar escalado, separación de preocupaciones (API + trabajos en segundo plano), o preparación para despliegue en producción de micro‑servicios. |

**Recomendación para este proyecto**: Comenzar con un **único contenedor del backend** (FastAPI + uvicorn) para mantener el archivo `docker-compose.yml` conciso y centrarse en dominar la comunicación entre contenedores. Más adelante, experimentar con **dividir el backend** en un contenedor de API y otro separado (p. ej., usando `celery` + Redis) para observar cómo cambian el escalado y las redes en Docker Compose.

---

## 6. Lista de Verificación para “Hecho”

- [ ] `frontend/Dockerfile` construye la app React y sirve en el puerto 5173.
- [ ] `backend/Dockerfile` instala dependencias, ejecuta FastAPI en `0.0.0.0:8000`.
- [ ] `docker-compose.yml` levanta los 4 servicios + redes + volúmenes.
- [ ] El frontend puede llamar a `/api/categories` vía `http://backend:8000/api/categories`.
- [ ] El backend se conecta a PostgreSQL y Redis sin errores.
- [ ] Docs OpenAPI accesibles en `http://localhost:8000/docs`.
- [ ] Opcional: escalar el backend con `docker compose up --scale backend=2` y observar sesiones duplicadas (asegurarse de que el estado esté basado en Redis).

---

## 7. Objetivos de Aprendizaje (Por qué esto importa)

1. **Imágenes Docker** – Construir imágenes mínimas para cada ecosistema (Python, Node).
2. **Redes Docker** – Usar bridge/networking para que los contenedores se comuniquen por nombre de servicio.
3. **Volúmenes** – Persistir datos de la base de datos y caché de Redis entre reinicios de contenedor.
4. **Orquestación con Compose** – Definir dependencias (`depends_on`), inyección de variables de entorno y escalado de servicios.
5. **Comunicación inter‑servicio** – API HTTP, caché Redis y persistencia PostgreSQL.
6. **Buenas prácticas** – Separación de preocupaciones, configuración basada en entorno, evitación de credenciales codificadas.

---
*Este documento de planificación guiará la creación del proyecto Gameus dockerizado y servirá de referencia mientras exploras la orquestación con Docker Compose.*

## 9. Logica de Juego

Descripción detallada del flujo de una partida en Gameus, cómo se gestiona el estado y la interacción entre los componentes.

### Flujo de una partida

1. **Inicio de sesión**  
   - El cliente (frontend) envía una petición `POST /api/game/start` con el cuerpo `{ "category": "animales" }`.  
   - El backend genera un `session_id` (UUID), carga la lista de cartas correspondientes a la categoría seleccionada desde la base de datos o un caché estático, y devuelve:  
     ```json
     {
       "session_id": "c3f0f7a9‑...",
       "grid_size": 4,
       "cards": [
         {"id":0,"label":"🐺","flipped":false,"matched":false},
         {"id":1,"label":"🐺","flipped":false,"matched":false},
         ...
       ]
     }
     ```  
   - El estado completo de la sesión se almacena en **Redis** bajo la clave `gameus:session:<session_id>` para acceso rápido y consistencia entre posibles réplicas del backend.

2. **Voltear una carta**  
   - El cliente ejecuta `POST /api/game/flip` con `{ "session_id": "...", "index": 3 }`.  
   - El backend recupera el estado de la sesión de Redis, marca la carta como `flipped: true` y comprueba si es la primera o la segunda carta volteada en el turno actual.  
   - **Lógica de emparejamiento**:  
     - Si es la primera carta del turno, se guarda su `id` y `label` en la variable de turno.  
     - Si es la segunda carta, se compara su `label` con la primera.  
       - Si coinciden, ambas se marcan `matched: true` y se quedan abiertas.  
       - Si no coinciden, ambas se vuelven a cerrar (`flipped: false`) después de un breve retraso (por ejemplo, 800 ms) para dar al usuario retroalimentación visual.  
   - El estado actualizado se vuelve a escribir en Redis y el backend devuelve:  
     ```json
     {
       "card_state": "open",
       "matched": true|false,
       "exposed": [list of exposed card ids],
       "moves": 12,
       "time_elapsed": 234
     }
     ```

3. **Temporizador**  
   - Cada sesión inicia un contador en el frontend (usando `setInterval`) que envía el `time_elapsed` cada petición o lo guarda en Redis con una clave de tiempo (`gameus:timer:<session_id>`).  
   - El backend puede validar el tiempo al finalizar la partida y usarlo para calcular la puntuación.

4. **Finalizar partida y guardar puntuación**  
   - Cuando el usuario ha emparejado todas las parejas, el frontend llama a `POST /api/score` con `{ "session_id": "...", "moves": 15, "time_seconds": 180, "user": "jugador1" }`.  
   - El backend persiste el registro en **PostgreSQL** (tabla `scores`) y opcionalmente actualiza un ranking en Redis (`gameus:leaderboard:<category>`).  
   - La respuesta devuelve el nuevo registro: `{ "id": 42, "score": ... }`.

### Almacenamiento de estado en Redis

- **Clave**: `gameus:session:<session_id>` → JSON con campos `cards[]`, `moves`, `time_elapsed`, `exposed`, `matched[]`.  
- **TTL**: Opcional, por ejemplo 24 h de inactividad, tras lo cual la sesión se elimina automáticamente.  
- **Ventaja**: Permite escalar el backend con varios contenedores (`--scale backend=3`) manteniendo el estado consistente sin compartir memoria local.

### Interacción diagrama

```
+----------------+      +-------------------+      +-------------------+
|  Frontend (V)  | <---> |  Backend (FastAPI) | <---> |  Redis (Cache)    |
+----------------+      +-------------------+      +-------------------+
          |  POST /game/start                |  GET/SET session key
          |--------------------------------->|
          | <------- 200 Session JSON --------|
          |
          |  POST /game/flip {index}
          |--------------------------------->|
          | <------- 200 Updated state --------|
          |
          |  POST /score {moves, time, user}
          |--------------------------------->|
          | <------- 200 OK -------------------|
```

### Consideraciones para la escalabilidad

- **Múltiples réplicas del backend**: Al usar Redis como almacén central del estado de la sesión, cada réplica puede atender cualquier petición de un jugador sin necesidad de sesión local pegajosa.  
- **Invalidación**: Cuando un usuario cierra el navegador o la sesión expira, se debe eliminar la clave en Redis (`DELETE gameus:session:<session_id>`) para liberar memoria.  
- **Persistencia**: Los datos de puntuación van a PostgreSQL; Redis solo guarda el estado temporal.

### Resumen de endpoints (recapitulando la lógica)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `POST` | `/api/game/start` | Crear nueva sesión, devolver `session_id` y distribución de cartas. |
| `POST` | `/api/game/flip` | Voltear carta por índice, actualizar estado en Redis, devolver `card_state` y `matched`. |
| `GET` | `/api/game/status/{session_id}` | Leer estado actual (cartas volteadas, movimientos, temporizador). |
| `POST` | `/api/score` | Guardar puntuación definitiva en PostgreSQL y opcional actualización del leaderboard. |

---

## 10. Estructura de carpetas y archivos

A continuación se muestra la árbol de directorios que se utilizará para organizar el proyecto Gameus. Cada carpeta tiene un propósito claro y contiene los archivos necesarios para el funcionamiento de la aplicación.

```
gameus/
├─ Planning.md              # Este documento de planificación
├─ docker-compose.yml       # Orquestación de todos los servicios con Docker Compose
├─ backend/
│  ├─ app/
│  │  ├─ __init__.py
│  │  ├─ main.py          # Punto de entrada de FastAPI
│  │  ├─ configs/
│  │  │  └─ settings.py   # Variables de entorno y configuración
│  │  ├─ models/
│  │  │  ├─ __init__.py
│  │  │  └─ base.py       # Modelos SQLAlchemy base
│  │  ├─ schemas/
│  │  │  └─ __init__.py   # Pydantic schemas para validación
│  │  ├─ routes/
│  │  │  ├─ __init__.py
│  │  │  ├─ categories.py # Endpoints de categorías
│  │  │  ├─ game.py       # Endpoints de lógica del juego
│  │  │  └─ scores.py     # Endpoints de puntuaciones
│  │  └─ db/
│  │     └─ __init__.py   # Configuración de la sesión de base de datos
│  ├─ requirements.txt    # Dependencias Python
│  └─ Dockerfile          # Imagen del backend
├─ frontend/
│  ├─ src/
│  │  ├─ assets/          # Imágenes, iconos, estilos globales
│  │  ├─ components/
│  │  │  ├─ GameBoard.jsx       # Cuadrícula de cartas
│  │  │  ├─ CategorySelector.jsx # selector de categorías
│  │  │  └─ ScoreBoard.jsx      # Mostrar puntuaciones
│  │  ├─ pages/
│  │  │  ├─ Home.jsx            # Página principal
│  │  │  └─ GamePage.jsx        # Contenedor del juego
│  │  ├─ App.jsx                # Componente raíz con routing
│  │  ├─ main.jsx               # Punto de entrada ReactDOM
│  │  ├─ vite.config.js         # Configuración de Vite
│  │  └─ index.html             # Plantilla HTML
│  ├─ package.json              # Dependencias npm y scripts
│  └─ Dockerfile                # Imagen del frontend
├─ .env.example               # Ejemplo de variables de entorno (sin valores sensibles)
└─ .gitignore                 # Archivos y carpetas a ignorar por Git
```

### Descripción rápida de cada parte

| Carpeta / Archivo | Descripción |
|-------------------|-------------|
| `backend/app/main.py` | Crea la instancia `app` de FastAPI y carga rutas. |
| `backend/app/routes/game.py` | `POST /api/game/start`, `POST /api/game/flip`, `GET /api/game/status/{session_id}`. Contiene la lógica de emparejamiento y gestión de estado en Redis. |
| `backend/app/routes/categories.py` | `GET /api/categories`, `GET /api/categories/{category}`. |
| `backend/app/routes/scores.py` | `POST /api/score`, `GET /api/scores/{category}`. |
| `backend/app/db.py` | Configuración de SQLAlchemy engine y sesión. |
| `backend/requirements.txt` | `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg2-binary`, `redis`, `pydantic`, etc. |
| `backend/Dockerfile` | `FROM python:3.12-slim`, `WORKDIR /app`, instala dependencias, copia el código, `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`. |
| `frontend/src/components/` | Componentes de interfaz reutilizables construidos con React + Vite. |
| `frontend/src/pages/` | Páginas de la aplicación (enrutadas con React Router). |
| `frontend/Dockerfile` | Base `node:20-vite`, `WORKDIR /app`, `COPY package*.json .`, `RUN npm install`, `RUN npm run build`, sirve con `nginx` o `vite` dev server. |
| `frontend/package.json` | Scripts `dev`, `build`, `preview`. Dependencias `react`, `react-dom`, `vite`, `axios` (para llamadas API). |
| `docker-compose.yml` | Define 4 servicios (`frontend`, `backend`, `db`, `redis`) con redes `memorygame_net`, volúmenes `pg_data` y `redis_data`, y mapeo de puertos `5173:5173` y `8000:8000`. |
| `.env.example` | Contiene `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, etc., para que los desarrolladores copien y ajusten en su `.env` local. |
| `.gitignore` | Ignora `__pycache__`, `.env`, `node_modules`, `dist`, `.DS_Store`, etc. |

---
*Este documento de planificación guiará la creación del proyecto Gameus dockerizado y servirá de referencia mientras exploras la orquestación con Docker Compose.*

## 10. Roadmap de implementación

Los siguientes pasos se ejecutarán para materializar el proyecto Gameus:

0. **Preparación del repositorio** – Crear la carpeta `gameus`, copiar la estructura de carpetas mostrada en la sección 9, inicializar un repositorio Git y verificar que `.gitignore` y `.env.example` estén presentes.

1. **Backend – Dockerfile y dependencias** – Crear `backend/requirements.txt` (`fastapi`, `uvicorn[standard]`, `sqlalchemy`, `psycopg2‑binary`, `redis`, `pydantic`, `python‑dotenv`) y `backend/Dockerfile` (base `python:3.12‑slim`, `WORKDIR /app`, instalar requisitos, copiar código, `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`). Construir la imagen: `docker build -t gameus-backend ./backend`.

2. **Backend – Esqueleto FastAPI** – Archivos `backend/app/__init__.py`, `backend/app/main.py` (instancia `FastAPI` y raíz `"/"`), `backend/app/configs/settings.py` (lectura de variables con `python‑dotenv`), `backend/app/models/base.py` (`Base = declarative_base()`), `backend/app/db/__init__.py`. Probar localmente: `uvicorn app.main:app --reload`.

3. **Backend – Endpoints de categorías** – `backend/app/routes/categories.py` con `GET /api/categories` → lista `["animales","paises","ingles","figuras","frutas"]` y `GET /api/categories/{category}` → objeto con la categoría y items (placeholder o JSON). Registrar el router en `app/main.py` mediante `app.include_router()`. Verificar con `GET http://localhost:8000/api/categories`.

4. **Backend – Endpoints de juego y estado en Redis** – `backend/app/routes/game.py` con tres endpoints:
   - `POST /api/game/start` – recibe `{ "category": "animales" }`, genera `session_id` (UUID), carga la baraja de cartas, guarda el estado JSON en Redis con clave `gameus:session:<session_id>` y TTL opcional (24 h), devuelve `{ "session_id", "grid_size", "cards" }`.
   - `POST /api/game/flip` – recibe `{ "session_id": "...", "index": 3 }`, recupera el estado de Redis, alterna `flipped[index]`, implementa la lógica de emparejamiento (primera vs segunda carta del turno), actualiza `matched` y devuelve `{ "card_state", "matched", "exposed", "moves", "time_elapsed" }`.
   - `GET /api/game/status/{session_id}` – lee de Redis y devuelve el estado actual.
   Probar cada uno con `curl` o la documentación Swagger (`/docs`).

5. **Configuración y variables de entorno** – `.env.example` (raíz) con:
   ```
   DATABASE_URL=postgresql://postgres:password@db:5432/gameus
   REDIS_URL=redis://redis:6379/0
   SECRET_KEY=cambiar-por-clave-segura
   FRONTEND_URL=http://localhost:5173
   ```
   El backend debe leer estas variables al iniciar.

6. **Frontend – Dockerfile y package.json** – `frontend/Dockerfile` (etapa de build con `node:20‑vite`, etapa final con `nginx:alpine` que sirve `dist/`). `frontend/package.json` con scripts `"dev":"vite"`, `"build":"vite build"`, `"preview":"vite preview"` y dependencias `react`, `react‑dom`, `vite`, `axios`. Construir: `docker build -t gameus-frontend ./frontend`.

7. **Frontend – Componentes React** – Los siguientes componentes se ubicarán bajo `frontend/src/`:
   - `Home.jsx` – página inicial con `CategorySelector`; al seleccionar una categoría navega a `/game?category=...`.
   - `GamePage.jsx` – manejo de estado (`cards`, `flipped`, `matched`, `moves`, `timer`), fetch a `POST /api/game/start` al montar usando la categoría de la query string, y a `POST /api/game/flip` al hacer clic en una carta. Muestra el temporizador y los movimientos.
   - `GameBoard.jsx` – renderiza el grid de cartas recibidas como prop, cada tarjeta ejecuta `onFlip(id)`.
   - `CategorySelector.jsx` – botones por categoría (`animales`, `paises`, `ingles`, `figuras`, `frutas`) que invocan el callback `onSelect`.
   Ejecutar `npm run dev` y abrir `http://localhost:5173` para ver la interfaz.

8. **Frontend – Integración API** – La configuración `vite.config.js` ya tiene `base: './'`. La variable `VITE_API_URL` se define en `docker-compose.yml` como `http://backend:8000/api` y, en desarrollo local, puede sobreescribirse en `.env.local` (`VITE_API_URL=http://127.0.0.1:8000/api`). Usar `axios.post('/api/game/start', {...})` etc.; axios heredará la base `/api` del proxy de Vite.

9. **Docker Compose** – Archivo `docker-compose.yml` (ver sección 5) que define cuatro servicios (`frontend`, `backend`, `db`, `redis`), la red puente `memorygame_net`, los volúmenes `pg_data` y `redis_data`, y el mapeo de puertos `5173:5173` y `8000:8000`. Levantar con `docker compose up --build`.

10. **Pruebas integradas** – Flujo completo:
    - Visitar `http://localhost:5173`, seleccionar “animales”.
    - El juego devuelve un `session_id` y muestra 8 cartas (4 parejas).
    - Voltear pares, observar la lógica de match/mismatch, actualización de movimientos y temporizador.
    - Al completar, llamar a `POST /api/score` con `{ "session_id": "...", "moves": 12, "time_seconds": 180, "user": "jugador1" }`.
    - Verificar en PostgreSQL (`docker exec -it db psql -U postgres -d gameus -c "SELECT * FROM scores;"`) y en Redis (`docker exec -it redis redis-cli KEYS 'gameus:session:*'`).
    - Probar escalado: `docker compose up --scale backend=3` y confirmar que cualquier réplica puede atender la misma sesión gracias a Redis.

11. **Limpieza y documentación final** – Agregar un `README.md` con instrucciones `docker compose up --build`, lista de variables de entorno, comandos de escalado y consideraciones de seguridad. Etiquetar la versión en Git (`git tag v1.0-docker`) y eliminar datos de prueba de las bases.

Una vez completados estos pasos, el proyecto Gameus estará totalmente dockerizado, con backend FastAPI, frontend React + Vite, PostgreSQL y Redis, orquestado mediante Docker Compose y listo para ser escalado o extendido.

## Estructura de carpetas y archivos

A continuación se muestra la árbol de directorios que se utilizará para organizar el proyecto Gameus. Cada carpeta tiene un propósito claro y contiene los archivos necesarios para el funcionamiento de la aplicación.

```
gameus/
├─ Planning.md              # Este documento de planificación
├─ docker-compose.yml       # Orquestación de todos los servicios con Docker Compose
├─ backend/
│  ├─ app/
│  │  ├─ __init__.py
│  │  ├─ main.py          # Punto de entrada de FastAPI
│  │  ├─ configs/
│  │  │  └─ settings.py   # Variables de entorno y configuración
│  │  ├─ models/
│  │  │  ├─ __init__.py
│  │  │  └─ base.py       # Modelos SQLAlchemy base
│  │  ├─ schemas/
│  │  │  └─ __init__.py   # Pydantic schemas para validación
│  │  ├─ routes/
│  │  │  ├─ __init__.py
│  │  │  ├─ categories.py # Endpoints de categorías
│  │  │  ├─ game.py       # Endpoints de lógica del juego
│  │  │  └─ scores.py     # Endpoints de puntuaciones
│  │  └─ db/
│  │     └─ __init__.py   # Configuración de la sesión de base de datos
│  ├─ requirements.txt    # Dependencias Python
│  └─ Dockerfile          # Imagen del backend
├─ frontend/
│  ├─ src/
│  │  ├─ assets/          # Imágenes, iconos, estilos globales
│  │  ├─ components/
│  │  │  ├─ GameBoard.jsx       # Cuadrícula de cartas
│  │  │  ├─ CategorySelector.jsx # selector de categorías
│  │  │  └─ ScoreBoard.jsx      # Mostrar puntuaciones
│  │  ├─ pages/
│  │  │  ├─ Home.jsx            # Página principal
│  │  │  └─ GamePage.jsx        # Contenedor del juego
│  │  ├─ App.jsx                # Componente raíz con routing
│  │  ├─ main.jsx               # Punto de entrada ReactDOM
│  │  ├─ vite.config.js         # Configuración de Vite
│  │  └─ index.html             # Plantilla HTML
│  ├─ package.json              # Dependencias npm y scripts
│  └─ Dockerfile                # Imagen del frontend
├─ .env.example               # Ejemplo de variables de entorno (sin valores sensibles)
└─ .gitignore                 # Archivos y carpetas a ignorar por Git
```

### Descripción rápida de cada parte

| Carpeta / Archivo | Descripción |
|-------------------|-------------|
| `backend/app/main.py` | Crea la instancia `app` de FastAPI y carga rutas. |
| `backend/app/routes/categories.py` | `GET /api/categories`, `GET /api/categories/{category}`. |
| `backend/app/routes/game.py` | `POST /api/game/start`, `POST /api/game/flip`, `GET /api/game/status/{session_id}`. |
| `backend/app/routes/scores.py` | `POST /api/score`, `GET /api/scores/{category}`. |
| `backend/app/db.py` | Configuración de SQLAlchemy engine y sesión. |
| `backend/requirements.txt` | `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg2-binary`, `redis`, `pydantic`, etc. |
| `backend/Dockerfile` | `FROM python:3.12-slim`, `WORKDIR /app`, copia de `requirements.txt`, `RUN pip install -r requirements.txt`, copia del código, `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`. |
| `frontend/src/components/` | Componentes de interfaz reutilizables construidos con React + Vite. |
| `frontend/src/pages/` | Páginas de la aplicación (enrutadas con React Router). |
| `frontend/Dockerfile` | Base `node:20-vite`, `WORKDIR /app`, `COPY package*.json .`, `RUN npm install`, `RUN npm run build`, sirve con `nginx` o `vite` dev server. |
| `frontend/package.json` | Scripts `dev`, `build`, `preview`. Dependencias `react`, `react-dom`, `vite`, `axios` (para llamadas API). |
| `docker-compose.yml` | Define 4 servicios (`frontend`, `backend`, `db`, `redis`) con redes `memorygame_net`, volúmenes `pg_data` y `redis_data`, y mapeo de puertos `5173:5173` y `8000:8000`. |
| `.env.example` | Contiene `DATABASE_URL`, `REDIS_URL`, `SECRET_KEY`, etc., para que los desarrolladores copien y ajusten en su `.env` local. |
| `.gitignore` | Ignora `__pycache__`, `.env`, `node_modules`, `dist`, `.DS_Store`, etc. |