import React, { useState } from 'react';

const categories = ['animales', 'paises', 'ingles', 'figuras', 'frutas'];

export const CategorySelector = ({ onSelect }: { onSelect: (cat: string) => void }) => {
  return (
    <div className="category-selector">
      {categories.map((cat) => (
        <button
          key={cat}
          onClick={() => onSelect(cat)}
          className="category-btn"
        >
          {cat}
        </button>
      ))}
    </div>
  );
};