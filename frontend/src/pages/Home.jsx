import React from 'react';
import { useNavigate } from 'react-router-dom';
import { CategorySelector } from '../components/CategorySelector';

export const Home = () => {
  const navigate = useNavigate();

  const startGame = (category: string) => {
    navigate(`/game?category=${category}`);
  };

  return (
    <div className="home">
      <h1>Gameus - Juego de Memoria</h1>
      <p>Selecciona una categoría para comenzar:</p>
      <CategorySelector onSelect={startGame} />
    </div>
  );
};