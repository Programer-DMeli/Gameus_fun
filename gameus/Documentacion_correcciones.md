# Documentación de correcciones

## Cambios realizados

### Frontend
- Se reemplazó `FROM node:20-vite` por `FROM node:20-alpine`. La etiqueta original no existe en Docker Hub; `vite` es una dependencia de la aplicación, no una variante oficial de la imagen Node.
- Se mantuvo una compilación multi-stage: Node compila la aplicación y Nginx sirve los archivos generados.
- Se creó `frontend/index.html` en la raíz del contexto porque Vite busca allí su punto de entrada por defecto. El archivo existente dentro de `src/` no era descubierto en la ubicación habitual.
- Se agregó `react-router-dom` a las dependencias, ya que la aplicación lo importa para gestionar rutas.
- Se retiraron anotaciones de TypeScript de archivos `.jsx`, pues el compilador los procesa como JavaScript.
- Se completó la navegación de `Home.jsx`, que tenía una expresión incompleta.
- Se agregó `frontend/nginx.conf` para servir la SPA y reenviar las solicitudes `/api/` al servicio backend.
- Se configuró el puerto publicado como `5173:80`: el puerto interno del contenedor Nginx es el 80.

### Backend
- Se declaró `EXPOSE 8000` y se conservaron los ajustes de ejecución para FastAPI/Uvicorn.
- Se corrigieron los imports de routers para que coincidan con el comando `uvicorn app.main:app` y la estructura de paquetes.
- Se corrigió el endpoint raíz para que devuelva explícitamente su respuesta.
- Se eliminó el prefijo duplicado de categorías, que generaba rutas `/categories/api/categories` en lugar de `/api/categories`.

### Docker Compose y configuración
- Se mantuvieron los cuatro servicios: frontend, backend, PostgreSQL y Redis, dentro de la misma red.
- Se alineó la base configurada por `DATABASE_URL` con `POSTGRES_DB` (`gameus`). El volumen persistente ya contenía una base previa, por lo que también se creó la base esperada en el contenedor en ejecución.
- Se agregaron `.dockerignore` para excluir dependencias locales, cachés, Git y archivos `.env` de los contextos de build.
- Se conservaron las variables de configuración en Compose en lugar de incorporarlas a las imágenes.

## Recomendaciones para futuros proyectos

1. Comprueba las etiquetas disponibles de cada imagen base antes de escribir `FROM`. No agregues nombres de frameworks o herramientas como si fueran variantes de imagen, salvo que estén publicadas como tags.
2. Distingue las imágenes base de las dependencias de la aplicación. Instala Vite, React Router y demás paquetes desde el manifiesto del proyecto.
3. Confirma la estructura que espera cada herramienta. Por ejemplo, Vite espera `index.html` en la raíz de su directorio de trabajo, salvo que se configure de otra manera.
4. Usa extensiones coherentes con el código: `.jsx` para JavaScript/JSX y `.tsx` para TypeScript/JSX con una configuración TypeScript adecuada.
5. Alinea el puerto del contenedor con el proceso que realmente escucha dentro de él. Publica `host:contenedor` correctamente en Compose.
6. Para servir un frontend estático con Nginx y consumir una API, configura un proxy inverso o establece una URL de API accesible desde el navegador. El nombre `backend` solo se resuelve dentro de la red Docker, no directamente desde el navegador del usuario.
7. Revisa cada prefijo de rutas en un solo lugar. Evita concatenar el mismo prefijo en el router y al registrarlo en la aplicación.
8. Mantén sincronizados el nombre de la base en `DATABASE_URL` y `POSTGRES_DB`. Los volúmenes persisten su estado y cambiar una variable no renombra automáticamente una base ya creada.
9. Usa `.dockerignore` para reducir el contexto y prevenir que archivos locales o secretos entren en una imagen. No incluyas contraseñas ni claves en Dockerfiles o imágenes.
10. Verifica por etapas: valida Compose, construye imágenes, inicia servicios y prueba endpoints HTTP y conectividad con las dependencias.

## Comandos de verificación

```sh
docker compose config --quiet
docker compose build
docker compose up --pull always -d
docker compose ps
```

Para apagar los servicios sin borrar los datos persistidos:

```sh
docker compose down
```
