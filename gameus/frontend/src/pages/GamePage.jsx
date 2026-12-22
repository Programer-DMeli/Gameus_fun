import { useState, useEffect, useRef } from "react";
import axios from "axios";
import GameBoard from "../components/GameBoard";

export default function GamePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [cardsState, setCardsState] = useState<any[]>([]); // Estado desde el backend
  const [moves, setMoves] = useState(0);
  const [timeElapsed, setTimeElapsed] = useState(0);
  const [category, setCategory] = useState("");
  const [timerInterval, setTimerInterval] = useState<NodeJS.Timeout | null>(null);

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
    setCardsState(response.data.cards);
    setMoves(0);
    setTimeElapsed(0);
  };

  const handleFlip = async (index: number) => {
    const response = await axios.post("/api/game/flip", {
      session_id: sessionId,
      index,
    });

    // Actualizar estado completamente desde la respuesta del backend
    // Esta es la fuente de verdad - evita inconsistencias locales
    setCardsState(response.data.cards);
    setMoves(response.data.moves);
    setTimeElapsed(response.data.time_elapsed);

    // Si todas las parejas están encontradas, enviar puntuación
    if (response.data.cards.every((c: any) => c.matched)) {
      await axios.post("/api/score", {
        session_id: sessionId,
        moves: response.data.moves,
        time_seconds: response.data.time_elapsed,
        user: "jugador1",
      });
    }
  };

  useEffect(() => {
    // Detectar cuándo el juego termina para mostrar mensaje
    // (ya se maneja en handleFlip, pero este effect puede agregar UI future)
  }, [cardsState.every((c: any) => c.matched)]);

  return (
    <div>
      <h1>Gameus - Memoria</h1>
      <p>Categoría: {category}</p>
      <div className="game-info">
        <p className="moves-label">Movimientos: <span className="moves-count">{moves}</span></p>
        <p className="timer-label">Tiempo: <span className="timer-value">{timeElapsed}</span>s</p>
      </div>
      <GameBoard cards={cardsState} onFlip={handleFlip} />
    </div>
  );
}