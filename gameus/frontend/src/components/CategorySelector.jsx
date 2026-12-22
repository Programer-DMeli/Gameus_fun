import React from "react";
//Permite seleccionar una categoría y navegar a la página de juego correspondiente

export default function CategorySelector({ onSelectCategory }) {
  const categories = ["animales", "paises", "ingles", "figuras", "frutas"];

  return (
    <div className="category-selector">
      <h2>Seleccionar categoría</h2>
      <div className="categories">
        {categories.map((category) => (
          <button
            key={category}
            className="category-button"
            onClick={() => onSelectCategory(category)}
          >
            {category}
          </button>
        ))}
      </div>
    </div>
  );
}