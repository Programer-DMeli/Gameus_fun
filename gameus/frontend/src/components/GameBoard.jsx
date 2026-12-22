import React from "react";

interface CardProps {
  id: number;
  label: string;
  flipped: boolean;
  matched: boolean;
  onFlip: (id: number) => void;
}

interface GameBoardProps {
  cards: CardProps[];
  onFlip: (id: number) => void;
}

export default function GameBoard({ cards, onFlip }: GameBoardProps) {
  return (
    <div className="game-board">
      {cards.map((card) => (
        <div
          key={card.id}
          className={`card ${card.matched ? "matched" : card.flipped ? "flipped" : ""}`}
          onClick={() => onFlip(card.id)}
        >
          <span>{card.matched || card.flipped ? card.label : "📋"}</span>
        </div>
      ))}
    </div>
  );
}