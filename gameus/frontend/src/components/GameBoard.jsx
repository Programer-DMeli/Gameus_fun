export default function GameBoard({ cards, onFlip, disabled = false }) {
  return (
    <div className="game-board">
      {cards.map((card) => (
        <button
          type="button"
          key={card.id}
          aria-label={`Carta ${card.id + 1}: ${card.matched || card.flipped ? card.label : "oculta"}`}
          aria-pressed={card.flipped || card.matched}
          disabled={disabled || card.flipped || card.matched}
          className={`card ${card.matched ? "matched" : card.flipped ? "flipped" : ""}`}
          onClick={() => onFlip(card.id)}
        >
          <span className="card-inner" aria-hidden="true">
            <span className="card-back">📋</span>
            <span className="card-front">{card.label}</span>
          </span>
        </button>
      ))}
    </div>
  );
}
