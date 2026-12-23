"""Catálogo inicial curado de acertijos en español."""
from app.domain.riddles.riddle import Choice, Difficulty, Riddle, Topic


def riddle(id, title, topic, difficulty, question, options, correct_option_id, explanation):
    return Riddle(
        id=id, title=title, topic=topic, difficulty=difficulty, question=question,
        choices=tuple(Choice(key, text) for key, text in zip(("a", "b", "c", "d"), options)),
        correct_option_id=correct_option_id, explanation=explanation,
    )


INITIAL_RIDDLES = (
    riddle(
        "biblioteca-silenciosa", "La biblioteca silenciosa", Topic.LOGIC, Difficulty.BASIC,
        "Todos los libros prestados están etiquetados. Este libro no tiene etiqueta. ¿Qué conclusión es necesariamente verdadera?",
        ("Está prestado", "No está prestado", "Es un libro nuevo", "Pertenece a otra biblioteca"),
        "b",
        "Si todos los libros prestados tienen etiqueta, un libro sin etiqueta no puede estar prestado. Es la contraposición de la regla.",
    ),
    riddle(
        "turno-del-taller", "El turno del taller", Topic.LOGIC, Difficulty.BASIC,
        "Para abrir un taller se necesitan una llave y un código. Julia tiene la llave, pero no conoce el código. ¿Puede abrirlo ella sola con lo que tiene?",
        ("Sí, la llave es suficiente", "Sí, cualquier código sirve", "No, también necesita el código", "Solo si es de día"),
        "c",
        "La regla exige las dos condiciones a la vez. Tener únicamente la llave no satisface el requisito del código.",
    ),
    riddle(
        "mensajes-del-club", "Mensajes del club", Topic.LOGIC, Difficulty.INTERMEDIATE,
        "Si el club se reúne, envía un aviso. Si envía un aviso, Luis lo lee. Hoy Luis no leyó ningún aviso del club. ¿Qué se deduce de las dos reglas?",
        ("El club se reunió", "El club envió un aviso", "Luis llegó tarde", "El club no se reunió"),
        "d",
        "Una reunión implica que se envíe un aviso y que Luis lo lea. Como Luis no lo leyó, no pudo producirse la reunión según esas reglas.",
    ),
    riddle(
        "mosaico-alternante", "El mosaico alternante", Topic.PATTERNS, Difficulty.BASIC,
        "Un mosaico repite siempre el mismo bloque de tres figuras: círculo, triángulo, triángulo. ¿Qué figura ocupa la posición 8?",
        ("Triángulo", "Círculo", "Cuadrado", "Rombo"),
        "a",
        "Las posiciones 1, 4 y 7 son círculos. Las posiciones 8 y 9 son los dos triángulos del tercer bloque.",
    ),
    riddle(
        "pares-de-colores", "Pares de colores", Topic.PATTERNS, Difficulty.BASIC,
        "Una fila repite dos fichas verdes y una violeta. Si empieza con verde y tiene exactamente 12 fichas, ¿cuántas son violetas?",
        ("3", "6", "4", "8"),
        "c",
        "Cada bloque de tres tiene una ficha violeta. En 12 fichas hay cuatro bloques completos, por tanto hay cuatro violetas.",
    ),
    riddle(
        "cuadricula-escalonada", "Cuadrícula escalonada", Topic.PATTERNS, Difficulty.INTERMEDIATE,
        "El primer dibujo tiene una fila de 1 ficha. Cada dibujo añade una fila con dos fichas más que la anterior (3, 5, 7…). ¿Cuántas fichas tiene el quinto dibujo en total?",
        ("16", "25", "21", "27"),
        "b",
        "El quinto dibujo contiene las filas 1, 3, 5, 7 y 9. Su suma es 1 + 3 + 5 + 7 + 9 = 25 fichas.",
    ),
    riddle(
        "escalera-numerica", "Escalera numérica", Topic.SEQUENCES, Difficulty.BASIC,
        "Una secuencia aumenta siempre en cinco unidades: 4, 9, 14, 19, … ¿Cuál es el término siguiente?",
        ("23", "25", "29", "24"),
        "d",
        "Cada término se obtiene sumando 5 al anterior. Después de 19 viene 19 + 5 = 24.",
    ),
    riddle(
        "doble-cada-paso", "Doble en cada paso", Topic.SEQUENCES, Difficulty.BASIC,
        "La secuencia empieza en 3 y cada término es el doble del anterior: 3, 6, 12, 24, … ¿Qué número sigue?",
        ("48", "36", "42", "27"),
        "a",
        "La regla es multiplicar por 2 en cada paso. El siguiente término es 24 × 2 = 48.",
    ),
    riddle(
        "saltos-crecientes", "Saltos crecientes", Topic.SEQUENCES, Difficulty.INTERMEDIATE,
        "En la secuencia 2, 5, 9, 14, 20 los incrementos aumentan de uno en uno. ¿Cuál es el siguiente número?",
        ("25", "26", "27", "30"),
        "c",
        "Los incrementos son 3, 4, 5 y 6. El siguiente debe ser 7, así que 20 + 7 = 27.",
    ),
    riddle(
        "orden-de-llegada", "Orden de llegada", Topic.DEDUCTION, Difficulty.BASIC,
        "Eva llegó antes que Tomás, pero después de Ana. Los tres llegaron en momentos distintos. ¿Quién llegó primero?",
        ("Eva", "Ana", "Tomás", "No se puede saber"),
        "b",
        "Ana llegó antes que Eva y Eva antes que Tomás. Por eso el orden es Ana, Eva y Tomás.",
    ),
    riddle(
        "tazas-en-la-mesa", "Tres tazas en la mesa", Topic.DEDUCTION, Difficulty.INTERMEDIATE,
        "Hay tres tazas de colores distintos en fila: roja, azul y verde. La roja no está en ningún extremo y la verde está a su derecha. ¿Qué color está a la izquierda?",
        ("Verde", "Roja", "No se puede saber", "Azul"),
        "d",
        "La roja ocupa el centro. La verde está a su derecha, de modo que solo queda la taza azul para el extremo izquierdo.",
    ),
    riddle(
        "rutas-al-museo", "Rutas al museo", Topic.DEDUCTION, Difficulty.INTERMEDIATE,
        "Marta, Bruno y Clara van al museo, cada uno en un transporte distinto: bus, bici y metro. Marta no va en bus ni en metro. Bruno no va en metro. ¿Cómo viaja Clara?",
        ("En metro", "En bici", "En bus", "A pie"),
        "a",
        "Marta debe ir en bici. Bruno no puede usar bici ni metro, así que va en bus. El único transporte restante para Clara es el metro.",
    ),
)
