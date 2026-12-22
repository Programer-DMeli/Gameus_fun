import { useState, useEffect, useRef } from "react";
import axios from "axios";

export default function GamePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [cards, setCards] = useState<any[]>([]);
  const [flipped, setFlipped] = useState<string[]>([]);
  const [matched, setMatched] = useState<string[]>([]);
  const [moves, setMoves] = useState(0);
  const [timeElapsed, setTimeElapsed] = useState(0);
  const [timerInterval, setTimerInterval] = useState<NodeJS.Timeout | null>(null);
  const [category, setCategory] = useState<string>("");

  useEffect(() => {
    // Iniciar temporizador
    const interval = setInterval(() => {
      setTimeElapsed((prev) => prev + 1);
    }, 1000);
    setTimerInterval(interval);

    return () => clearInterval(interval);
  }, []);

  const startGame = async (cat: string) => {
    setCategory(cat);
    const response = await axios.post("/api/game/start", { category: cat });
    setSessionId(response.data.session_id);
    setCards(response.data.cards);
    setMoves(0);
    setTimeElapsed(0);
    setFlipped([]);
    setMatched([]);
  };

  const handleFlip = async (index: number) => {
    const response = await axios.post("/api/game/flip", {
      session_id: sessionId,
      index,
    });

    setCards(response.data.cards);
    setFlipped(response.data.exposed);
    setMatched([...matched, ...response.data.matched ? response.data.exposed : []]);
    setMoves(response.data.moves);
    setTimeElapsed(response.data.time_elapsed);

    // Verificar si ganó
    if (response.data.matched && response.data.exposed.length === cards.length) {
      // Enviar puntuación
      await axios.post("/api/score", {
        session_id: sessionId,
        moves: moves,
        time_seconds: timeElapsed,
        user: "jugador1",
      });
    }
  };

  return (
    <div>
      <h1>Gameus - Memoria</h1>
      <p>Categoría: {category}</p>
      <p>Movimientos: {moves} | Tiempo: {timeElapsed}s</p>
      <div className="game-board">
        {cards.map((card) => (
          <div
            key={card.id}
            className={`card ${flipped.includes(card.id) || matched.includes(card.id) ? "flipped" : ""} ${card.matched ? "matched" : ""}`}
            onClick={() => handleFlip(card.id)}
          >
            <span>{card.flipped || card.matched ? card.label : "📋"}</span>
          </div>
        ))}
      </div>
    </div>
  );
}