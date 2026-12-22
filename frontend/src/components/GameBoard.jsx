import React from 'react';

interface CardProps {
  id: number;
  label: string;
  flipped: boolean;
  matched: boolean;
  onFlip: (id: number) => void;
}

export const GameBoard = ({ cards, onFlip }: { cards: CardProps[]; onFlip: (id: number) => void }) => {
  return (
    <div className="game-board">
      {cards.map((card) => (
        <div
          key={card.id}
          className={`card ${card.flipped ? 'flipped' : ''} ${card.matched ? 'matched' : ''}`}
          onClick={() => onFlip(card.id)}
        >
          <span>{card.label}</span>
        </div>
      ))}
    </div>
  );
};