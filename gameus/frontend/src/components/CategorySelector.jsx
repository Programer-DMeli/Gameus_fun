import React from "react";

export default function CategorySelector({ onSelectCategory }: { onSelectCategory: (category: string) => void }) {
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