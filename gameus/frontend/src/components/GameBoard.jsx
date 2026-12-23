import { memo } from "react";
import { BrainCircuit, Check } from "lucide-react";

function GameBoard({ cards, onFlip, disabled = false, mode = "memory" }) {
  const vocabulary = mode === "vocabulary";
  return (
    <div className={`game-board${vocabulary ? " vocabulary-board" : ""}${vocabulary && cards.length <= 4 ? " compact-board" : ""}`} role="group" aria-label={vocabulary ? "Tablero de palabras y significados" : "Tablero de memoria"}>
      {cards.map((card) => {
        const unavailable = disabled || card.flipped || card.matched;
        const visible = card.matched || card.flipped;
        const state = card.matched ? "emparejada" : card.flipped ? "revelada" : "oculta";
        const kindLabel = card.kind === "word" ? "Palabra" : card.kind === "meaning" ? "Significado" : null;

        return (
          <button type="button" key={card.id}
            aria-label={`Carta ${card.id + 1}, ${state}${visible ? `, ${kindLabel ? kindLabel + ": " : ""}${card.label}` : ""}`}
            aria-pressed={visible}
            aria-disabled={unavailable}
            tabIndex={card.matched ? -1 : 0}
            className={`memory-card${card.matched ? " matched" : card.flipped ? " flipped" : ""}`}
            onClick={() => { if (!unavailable) onFlip(card.id); }}
          >
            <span className="card-inner" aria-hidden="true">
              <span className="card-back">
                <BrainCircuit size={38} strokeWidth={1.35} />
              </span>
              <span className="card-front">
                {vocabulary && visible && kindLabel && <><span className="card-kind">{kindLabel}:</span>{" "}</>}
                <span className="card-symbol">{card.label}</span>
                {card.matched && <span className="matched-mark"><Check size={15} strokeWidth={2.8} /></span>}
              </span>
            </span>
          </button>
        );
      })}
    </div>
  );
}

export default memo(GameBoard);
