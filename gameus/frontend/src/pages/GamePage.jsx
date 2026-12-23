import { useState, useEffect, useRef } from "react";
import { Link, useSearchParams } from "react-router-dom";
import axios from "axios";
import GameBoard from "../components/GameBoard";

export default function GamePage() {
  const [params] = useSearchParams();
  const category = params.get("category") || "";
  const [game, setGame] = useState(null);
  const [timeElapsed, setTimeElapsed] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [scoreStatus, setScoreStatus] = useState("");
  const [retry, setRetry] = useState(0);
  const [gameAttempt, setGameAttempt] = useState(0);
  const requestInFlight = useRef(false);
  const storageKey = `gameus:memory:${category}`;

  useEffect(() => {
    const controller = new AbortController();
    setGame(null);
    setLoading(true);
    setError("");
    setScoreStatus("");
    const restoreOrStart = async () => {
      const session = sessionStorage.getItem(storageKey);
      if (session) {
        try {
          return await axios.get(`/api/game/status/${session}`, { signal: controller.signal });
        } catch (err) {
          if (err.response?.status !== 404) throw err;
          sessionStorage.removeItem(storageKey);
        }
      }
      return axios.post("/api/game/start", { category }, { signal: controller.signal });
    };
    restoreOrStart()
      .then(({ data }) => {
        if (!controller.signal.aborted) {
          sessionStorage.setItem(storageKey, data.session_id);
          setGame(data);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) setError(err.response?.data?.detail || "No se pudo iniciar la partida.");
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [category, storageKey, gameAttempt]);

  useEffect(() => {
    setTimeElapsed(game?.time_elapsed || 0);
    if (!game || game.completed) return;
    const interval = setInterval(() => setTimeElapsed((value) => value + 1), 1000);
    return () => clearInterval(interval);
  }, [game]);

  useEffect(() => {
    if (!game?.hide_after_ms) return;
    const controller = new AbortController();
    const timeout = setTimeout(() => {
      axios.get(`/api/game/status/${game.session_id}`, { signal: controller.signal })
        .then(({ data }) => setGame(data))
        .catch(() => {
          if (!controller.signal.aborted) setError("No se pudo actualizar el tablero. Pulsa Sincronizar partida.");
        });
    }, game.hide_after_ms + 100);
    return () => { clearTimeout(timeout); controller.abort(); };
  }, [game]);

  useEffect(() => {
    if (!game?.completed) return;
    const controller = new AbortController();
    setScoreStatus("saving");
    axios.post("/api/scores", { session_id: game.session_id, user: "jugador1" }, { signal: controller.signal })
      .then(() => setScoreStatus("saved"))
      .catch(() => { if (!controller.signal.aborted) setScoreStatus("error"); });
    return () => controller.abort();
  }, [game?.completed, game?.session_id, retry]);

  const handleFlip = async (index) => {
    if (!game || game.completed || game.hide_after_ms || requestInFlight.current) return;
    requestInFlight.current = true;
    setBusy(true);
    setError("");
    try {
      const { data } = await axios.post("/api/game/flip", { session_id: game.session_id, index });
      setGame(data);
    } catch (err) {
      setError(err.response?.data?.detail || "No se pudo voltear la carta. Sincroniza la partida antes de continuar.");
    } finally {
      requestInFlight.current = false;
      setBusy(false);
    }
  };

  const synchronize = async () => {
    if (requestInFlight.current) return;
    requestInFlight.current = true;
    setBusy(true);
    try {
      const { data } = await axios.get(`/api/game/status/${game.session_id}`);
      setGame(data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "No se pudo sincronizar la partida.");
    } finally {
      requestInFlight.current = false;
      setBusy(false);
    }
  };

  const startNewGame = () => {
    sessionStorage.removeItem(storageKey);
    setGameAttempt((value) => value + 1);
  };

  return (
    <div className="game-section">
      <h1>Gameus - Memoria</h1>
      <Link to="/">Volver a categorías</Link>
      <p>Categoría: {category}</p>
      {loading && <p role="status">Iniciando partida…</p>}
      {error && <div role="alert">
        <p>{error}</p>
        {game ? <button disabled={busy} onClick={synchronize}>Sincronizar partida</button>
          : <button disabled={loading} onClick={() => setGameAttempt((value) => value + 1)}>Reintentar</button>}
      </div>}
      {game && <>
        <div className="game-info-card">
          <p>Movimientos: <span>{game.moves}</span></p>
          <p>Tiempo: <span>{timeElapsed}</span>s</p>
        </div>
        <GameBoard cards={game.cards} onFlip={handleFlip} disabled={busy || !!game.hide_after_ms || game.completed || !!error} />
        {game.completed && <div role="status">
          <h2>¡Partida completada!</h2>
          {scoreStatus === "saving" && <p>Guardando puntuación…</p>}
          {scoreStatus === "saved" && <p>Puntuación guardada correctamente.</p>}
          {scoreStatus === "error" && <><p>No se pudo guardar la puntuación.</p><button onClick={() => setRetry((value) => value + 1)}>Reintentar guardar puntuación</button></>}
          {scoreStatus === "saved" && <button onClick={startNewGame}>Jugar otra vez</button>}
        </div>}
        {error && !game.completed && <button disabled={busy} onClick={startNewGame}>Iniciar nueva partida</button>}
      </>}
    </div>
  );
}
