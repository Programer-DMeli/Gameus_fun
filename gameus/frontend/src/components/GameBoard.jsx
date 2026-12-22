import React from "react";

interface CardProps {
  id: number;
  label: string;
  flipped: boolean;
  matched: boolean;
  onFlip: (id: number) => void;
}

export default function GameBoard({ cards, onFlip }: { cards: CardProps[]; onFlip: (id: number) => void }) {
  return (
    <div className="grid">
      {cards.map((card) => (
        <div
          key={card.id}
          className="card"
          onClick={() => onFlip(card.id)}
        >
          <span>{card.flipped || card.matched ? card.label : "📋"}</span>
        </div>
      ))}
    </div>
  );
}