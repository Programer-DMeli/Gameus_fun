# Piloto gratuito de Gameus

## Objetivo y alcance

Evaluar si los retos se entienden, se completan y motivan a volver a practicar. El piloto incluye memoria visual, acertijos, diccionario y progreso. Todos los contenidos del MVP son gratuitos. El interés por Gameus Plus se consulta de forma voluntaria, sin realizar cobros.

Se propone un grupo inicial de 5 a 10 participantes adultos durante 7 días. La sesión de introducción dura aproximadamente 15 minutos. La participación es opcional.

## Inicio

1. Arrancar Gameus conforme a la configuración documentada en `Validacion_MVP.md`.
2. Facilitar el acceso local supervisado a [Gameus](http://localhost:5173). Para una prueba remota, configurar el dominio y HTTPS antes de invitar a participantes.
3. Cada participante elige un código aleatorio de 3 a 24 caracteres alfanuméricos. Si decide probar la cuenta, utiliza el nombre `piloto-CODIGO` y el correo ficticio `piloto-codigo@piloto.example.invalid` (en minúsculas). Elige una contraseña de prueba propia de al menos 15 caracteres que no use en otros servicios.
4. Empezar como invitado y explorar las cuatro tarjetas. Intentar las actividades siguientes sin ayuda inicial y comunicar cualquier problema al moderador.

| Tarea | Resultado observable |
|---|---|
| Memoria | Elegir una categoría y completar una partida. Identificar movimientos y tiempo. |
| Acertijos | Filtrar o elegir un reto, responder y explicar qué se aprendió de la solución. |
| Diccionario | Consultar una palabra, emparejar términos y significados, guardar una palabra y repasar la biblioteca. |
| Progreso | Iniciar sesión, completar una actividad nueva y localizar su historial y estadísticas. Recargar y comprobar que se conservan. |
| Continuidad | Volver en otro día, si se desea, y practicar otro reto. |

## Preguntas voluntarias al terminar

Registrar únicamente respuestas agregadas y notas sin nombres, correos, IP, contraseñas, capturas de cuentas ni identificadores.

| Pregunta | Respuesta |
|---|---|
| ¿Pudiste completar las cuatro tareas sin ayuda? | Sí / parcialmente / no |
| ¿Fue fácil encontrar y entender los retos? | 1–5 |
| ¿Te resultó útil para aprender o practicar? | 1–5 |
| ¿Volverías a usar Gameus durante la próxima semana? | Sí / quizás / no |
| ¿Qué te interesaría en una futura modalidad Plus? | Más retos / vocabulario especializado / estadísticas y repaso personalizados / ninguna |
| ¿Considerarías pagar por esas funciones si fueran útiles? | Sí / quizás / no / prefiero no responder |
| ¿Qué problema o mejora priorizarías? | Comentario opcional sin información personal |

## Indicadores de seguimiento

Desde `gameus/`, ejecutar después de cada periodo, con fechas UTC y límite final exclusivo.

```powershell
docker compose exec -T backend python -m app.adapters.outbound.postgres.pilot_metrics --desde 2026-12-23 --hasta 2026-12-30
```

Ajustar las fechas al piloto efectivo. La consulta devuelve únicamente cantidades agregadas de cuentas del piloto, participantes con actividad, participantes que completaron actividades en dos o más fechas distintas, partidas de memoria, partidas de vocabulario, acertijos respondidos y acertijos correctos. El porcentaje de retorno se calcula dividiendo los participantes recurrentes entre quienes completaron alguna actividad. La actividad invitada se observa durante las tareas y no se utiliza para identificar retornos.

La encuesta se resume con frecuencias por respuesta. Los resultados del grupo son exploratorios y las cifras pequeñas se mantienen dentro del equipo. El registro de progreso ya existente permite calcular los indicadores sin instalar rastreadores ni almacenar eventos de navegación adicionales.

## Estado del piloto

El recorrido técnico de las tareas fue verificado durante el hito 6. La consulta de línea base del 23 de diciembre de 2026 devolvió cero participantes registrados para el piloto. La sesión con participantes reales, la continuidad durante 7 días y las respuestas voluntarias se completarán cuando haya participantes disponibles.

| Indicador | Resultado real |
|---|---|
| Participantes | Pendiente |
| Participantes con actividad | Pendiente |
| Participantes recurrentes | Pendiente |
| Partidas y acertijos completados | Pendiente |
| Valoración de utilidad y facilidad | Pendiente |
| Interés por Plus | Pendiente |

Al terminar, recoger los problemas por frecuencia y gravedad, decidir qué corregir y qué hipótesis seguir evaluando antes de ampliar el producto.
