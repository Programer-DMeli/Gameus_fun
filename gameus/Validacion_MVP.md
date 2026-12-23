# Validación del MVP de Gameus — Hito 6

**Fecha de validación:** 23 de diciembre de 2026.

## Resultados técnicos

| Área | Resultado |
|---|---|
| Memoria visual | Las cinco categorías se completaron y sus resultados se persistieron. Reanudación, errores recuperables, teclado, táctil y solicitudes concurrentes comprobados. |
| Acertijos | Doce retos disponibles. Corrección y explicación, respuestas correctas e incorrectas, reintentos y persistencia idempotente comprobados. |
| Diccionario | Tres colecciones, dieciocho palabras, emparejamiento semántico, ficha, guardado, eliminación y repaso comprobados. |
| Progreso y cuentas | Historial y estadísticas derivados de registros reales. Sesiones, aislamiento entre cuentas, expiración y revocación JWT, registro y revocación WebAuthn con autenticador virtual comprobados. |
| Pruebas automatizadas | 14 pruebas de dominio/aplicación y 14 pruebas integradas (28 en total) superadas. |
| Interfaz | 12 auditorías axe-core de las seis rutas en claro y oscuro, además de los estados de juego, diálogo, biblioteca, resultado y cuenta autenticada; ninguna infracción automática en las reglas evaluadas. Se comprobaron 320, 390, 768, 1024 y 1440 px. |
| Seguridad de aplicación | Auditorías npm y pip-audit sin vulnerabilidades conocidas de las dependencias comprobadas. Vite 8.4.5, React Router 7.18.8 y pip 26.3.1. |
| Datos | Migración idempotente de contraseñas anteriores: 2 registros actualizados y 0 restantes sin hash. Acceso de una cuenta migrada comprobado con una credencial sintética en una transacción revertida. |
| Persistencia | Se recrearon Nginx, FastAPI y Redis y se reinició PostgreSQL. Se recuperaron la cuenta, la biblioteca, el progreso, el intento de acertijo, la carta revelada de la partida activa y el bloqueo del JWT revocado. |
| Piloto | Protocolo y consulta agregada comprobados con registros sintéticos revertidos. La consulta inicial de participantes reales devuelve 0. |

La comprobación manual de contraste de los colores del sistema dio como mínimo 4,78:1 en texto sobre los extremos del degradado claro y 7,76:1 en el oscuro. Los bordes de controles sobre superficies claras y oscuras alcanzaron 3,65:1 y 3,61:1 respectivamente con los ajustes del hito. La prueba automática se complementó con la revisión por teclado, táctil y foco. La conformidad integral con WCAG requiere evaluar también el uso con tecnologías de asistencia y participantes reales.

Se añadieron límites temporales en Redis, protección de valores sensibles en errores HTTP, caché privada de la API, cabeceras de seguridad y protección de contraseñas anteriores. La política de contraseña para altas utiliza un mínimo de 15 caracteres conforme a la recomendación para autenticación sin MFA. [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) y [HTTP Headers Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html).

### Auditoría de imágenes Docker

Docker Scout se ejecutó con las severidades crítica y alta en las imágenes utilizadas por los cuatro servicios. Para Nginx se seleccionó la variante oficial `alpine-slim`, aplicando las actualizaciones disponibles de Alpine. La imagen Redis se construye a partir de Redis 7 oficial y actualiza sus paquetes Alpine. PostgreSQL 15.20 y Redis 7.4.12 conservan sus versiones de mantenimiento y sus volúmenes.

| Imagen | Críticas antes → después | Altas antes → después | Avisos pendientes |
|---|---:|---:|---|
| `gameus-frontend` | 1 → 0 | 13 → 3 | BusyBox y musl. Sus versiones corregidas según Scout todavía no están disponibles en el repositorio estable consultado. |
| `gameus-redis` | 1 → 0 | 11 → 0 | Ningún aviso crítico o alto en la imagen examinada. |
| `gameus-backend` | 2 → 2 | 2 → 2 | Perl del sistema Debian, sin versión corregida según Scout. Scout también señala setuptools 70.3.0, mientras `pip show setuptools` y la búsqueda de archivos no localizaron una instalación independiente en el contenedor. |
| `postgres:15-alpine` | 4 → 4 | 33 → 33 | Biblioteca estándar Go 1.24.6 incluida en el ejecutable auxiliar gosu 1.20. El tag de mantenimiento disponible seguía apuntando al mismo digest al actualizarlo. |

Los avisos de imagen son detecciones de componentes y versiones. Su explotabilidad concreta requiere una evaluación según las rutas de ejecución y exposición del servicio. El análisis de dependencias Python y npm verificó por separado los paquetes de aplicación. Se eliminaron los avisos críticos detectados de zlib en Nginx y Redis, además de las actualizaciones disponibles de sus librerías.

Las comprobaciones funcionales permiten realizar el piloto local supervisado. Los avisos residuales de imágenes base deben volver a revisarse y resolverse o evaluarse antes de un despliegue público. Las bases de datos están disponibles únicamente en la red interna y los puertos web están vinculados al loopback.

### Rendimiento medido

Se utilizó Edge con Playwright, contextos nuevos en cada navegación y los servicios Docker en la misma máquina. Para móvil se emuló una conexión de 1,6 Mbps con latencia de 150 ms y CPU ralentizada 4×. El inicio se midió tres veces por perfil y se informa su peor muestra. Las demás pantallas tienen una muestra móvil.

| Pantalla | Perfil | LCP | Interfaz disponible | CLS | Transferencia | Interacción observada |
|---|---|---:|---:|---:|---:|---:|
| Inicio | Escritorio | 1,388 s | 0,297 s | 0,0012 | 293 KB | 64 ms |
| Inicio | Móvil | 2,020 s | 2,717 s | 0,0015 | 293 KB | 128 ms |
| Memoria | Móvil | 1,864 s | 2,264 s | 0 | 161 KB | 96 ms |
| Partida | Móvil | 1,752 s | 2,266 s | 0 | 162 KB | 96 ms |
| Acertijos | Móvil | 1,708 s | 2,481 s | 0 | 198 KB | 112 ms |
| Diccionario | Móvil | 1,576 s | 2,180 s | 0,0099 | 210 KB | 72 ms |
| Progreso (invitado) | Móvil | 1,736 s | 1,997 s | 0,0063 | 182 KB | 64 ms |

Todas las muestras alcanzan los objetivos de laboratorio de LCP ≤ 2,5 s y CLS ≤ 0,1. La interacción con el selector de tema registró como máximo 128 ms; los resultados de campo de INP se obtendrán con participantes. La transferencia HTTP incluye las portadas, fuentes, CSS y JavaScript descargados en cada contexto frío.

| API local (20 solicitudes por ruta) | Mediana | Percentil 95 |
|---|---:|---:|
| Categorías | 2,0 ms | 2,9 ms |
| Catálogo de acertijos | 5,5 ms | 7,0 ms |
| Colecciones | 5,4 ms | 6,1 ms |
| Progreso de cuenta nueva | 10,5 ms | 13,9 ms |

Nginx sirve los recursos con nombre versionado mediante caché inmutable y comprime texto, CSS, JS y JSON con gzip. El HTML se revalida y la API utiliza `no-store`. Los recursos estáticos inexistentes responden 404.

## Configuración y arranque

El entorno utiliza los cuatro servicios de Docker Compose. PostgreSQL y Redis permanecen en la red interna de Compose. El frontend y la API directa se publican en la interfaz local de la máquina.

Requisitos

- Docker Desktop con Compose.
- Para repetir las pruebas unitarias en el host, Python 3.12 o superior.
- Para la validación en navegador, Node.js 24 y Edge instalado, o Chromium instalado mediante Playwright.

Desde la carpeta `gameus/`, crear `.env` a partir de `.env.example` si todavía no existe. Asignar una clave JWT aleatoria estable de al menos 32 bytes. Puede generarse en local con `python -c "import secrets; print(secrets.token_urlsafe(48))"` y guardarse como `SECRET_KEY` en `.env`. El archivo está ignorado por Git. Conservar la clave al recrear los contenedores permite que las sesiones sigan válidas hasta su expiración.

Para un entorno nuevo, elegir `POSTGRES_PASSWORD` y el valor correspondiente en `DATABASE_URL`. Si ya existe un volumen PostgreSQL, el cambio de contraseña del usuario de base de datos requiere actualizarla dentro de PostgreSQL antes de modificar la URL. Conservar `pg_data` y `redis_data` entre arranques.

```powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:5173/api/categories
```

- Base web [localhost:5173](http://localhost:5173).
- API y Swagger [localhost:8000/docs](http://localhost:8000/docs).
- `WEBAUTHN_ORIGIN=http://localhost:5173` y `WEBAUTHN_RP_ID=localhost` para la ceremonia de registro de llaves en navegadores compatibles.

Para una prueba supervisada remota, configurar primero un dominio, terminación TLS y un proxy HTTPS que exponga únicamente el frontend. Ajustar `FRONTEND_URL`, `WEBAUTHN_ORIGIN` y `WEBAUTHN_RP_ID` al origen y dominio reales, utilizar credenciales de base de datos propias y establecer límites por cliente en el proxy perimetral. Esta validación se realiza en el entorno local.

## Pruebas repetibles

Desde `gameus/`, ejecutar cada prueba integrada contra el backend activo.

```powershell
Get-Content -Raw -Encoding UTF8 backend/tests/test_game_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_riddle_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_vocabulary_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_progress_flow.py | docker compose exec -T backend python -
Get-Content -Raw -Encoding UTF8 backend/tests/test_security_flow.py | docker compose exec -T backend python -
```

Pruebas de dominio y aplicación (independientes de infraestructura).

```powershell
cd backend
foreach ($name in 'memory','riddles','vocabulary','accounts','progress') {
    python -m unittest discover -s tests -p "test_$name.py" -v
}
cd ..
```

Las pruebas integradas crean cuentas ficticias y resultados de prueba en los servicios activos. Las comprobaciones de migración y consulta agregada utilizan transacciones que se revierten. Los resultados de las pruebas automáticas quedan fuera del grupo del piloto.

Validación reproducible de accesibilidad y rendimiento en Edge.

```powershell
cd frontend
npm ci
npm audit
npm run build
npm run validate
```

El comando permite `-- --accessibility-only` y `-- --performance-only`. Para usar Chromium, ejecutar `npx playwright install chromium` y establecer `$env:GAMEUS_BROWSER="chromium"`. La variable `GAMEUS_URL` permite cambiar la URL base. La auditoría examina las rutas principales en claro y oscuro, desbordamiento horizontal desde 320 px, teclado, movimiento reducido, errores JavaScript y CSP. Las mediciones usan contextos nuevos con caché fría, tanto escritorio como emulación móvil con latencia de 150 ms, descarga de 1,6 Mbps, subida de 750 kbps y CPU 4×.

Los objetivos orientativos de Core Web Vitals son LCP ≤ 2,5 s, CLS ≤ 0,1 e INP ≤ 200 ms en datos de campo. Los valores de laboratorio sirven para detectar problemas locales. La duración de la interacción con el selector de tema es una muestra de Event Timing. Las métricas de campo se obtendrán durante una evaluación posterior con tráfico real. [Web Vitals](https://web.dev/articles/vitals).

Auditoría de dependencias Python en la imagen final, sin modificar los paquetes del servicio activo.

```powershell
docker run --rm gameus-backend sh -c 'python -m venv /tmp/audit && /tmp/audit/bin/pip install --quiet pip-audit && /tmp/audit/bin/pip-audit --path /usr/local/lib/python3.12/site-packages --progress-spinner off'
docker compose exec -T backend python -m pip check
```

Auditoría de las imágenes locales y revisión posterior de sus parches.

```powershell
docker scout cves --only-severity critical,high local://gameus-frontend
docker scout cves --only-severity critical,high local://gameus-backend
docker scout cves --only-severity critical,high local://gameus-redis
docker scout cves --only-severity critical,high local://postgres:15-alpine
```

Para actualizaciones de mantenimiento, ejecutar `docker compose pull db` y reconstruir con `docker compose build --pull --no-cache` en el momento previsto de mantenimiento. A continuación, ejecutar `docker compose up -d --wait`, repetir las pruebas y confirmar los volúmenes.

## Piloto gratuito

El protocolo de tareas, cuestionario voluntario, alias y consulta de indicadores están disponibles en [Piloto_MVP.md](Piloto_MVP.md). El piloto puede medir uso recurrente y actividades completadas mediante consultas agregadas de PostgreSQL. El interés por Plus se recoge con preguntas voluntarias. Las mediciones se limitan al periodo y a las cuentas pseudónimas creadas para esta evaluación.
