import memoryCover from "./assets/covers/memoria.webp";
import riddlesCover from "./assets/covers/acertijos.webp";
import dictionaryCover from "./assets/covers/diccionario.webp";
import progressCover from "./assets/covers/progreso.webp";

export const modules = [
  {
    path: "/memoria",
    title: "Memoria visual",
    description: "Entrena tu memoria encontrando parejas de cartas.",
    cover: memoryCover,
  },
  {
    path: "/acertijos",
    title: "Acertijos",
    description: "Pon a prueba tu lógica con retos y rompecabezas.",
    cover: riddlesCover,
  },
  {
    path: "/diccionario",
    title: "Diccionario dinámico",
    description: "Descubre nuevas palabras y aprende su significado.",
    cover: dictionaryCover,
  },
  {
    path: "/progreso",
    title: "Mi progreso",
    description: "Descubre cuánto has aprendido y sigue mejorando.",
    cover: progressCover,
  },
];
