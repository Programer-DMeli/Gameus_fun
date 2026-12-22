import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { GameBoard } from '../components/GameBoard';
import { CategorySelector } from '../components/CategorySelector';

export const GamePage = () => {
  const [category, setCategory] = useState<string>('');
  const [cards, setCards] = useState<any[]>([]);
  const [flipped, setFlipped] = useState<Set<number>>(new Set());
  const [matched, setMatched] = useState<Set<number>>(new Set());
  const [moves, setMoves] = useState(0);
  const [timer, setTimer] = useState(0);
  const [timerId, setTimerId] = useState<NodeJS.Timeout | null>(null);
  const params = useSearchParams();
  const categoryFromRoute = params.get('category') || '';

  useEffect(() => {
    if (categoryFromRoute) {
      setCategory(categoryFromRoute);
    }
  }, [categoryFromRoute]);

  useEffect(() => {
    if (!category) return;
    // Fetch cards from backend API
    // placeholder: simulate cards
    const mockCards = Array.from({ length: 8 }, (_, i) => ({
      id: i,
      label: `item ${i}`,
    }));
    setCards(mockCards);
  }, [category]);

  const handleFlip = (id: number) => {
    setFlipped(prev => {
      const next = new Set(prev);
      next.add(id);
      return next;
    });
    setMoves(prev => prev + 1);
    // Simple match logic placeholder
    if (flipped.has(id)) {
      // check match
    }
  };

  return (
    <div className="game-page">
      <h2>Categoría: {category}</h2>
      <p>Movimientos: {moves}</p>
      <p>Tiempo: {timer} seg</p>
      <GameBoard cards={cards} onFlip={handleFlip} />
      <CategorySelector onSelect={() => {}} />
    </div>
  );
};