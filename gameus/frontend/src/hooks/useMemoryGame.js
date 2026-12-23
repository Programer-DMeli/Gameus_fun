import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import { gameStorageKey, sessionStorageValue } from "../utils/gameStorage";
import { messageFor } from "../utils/apiErrors";
import { requestOptions } from "../utils/apiAuth";

export default function useMemoryGame(category, onCelebrate, { mode = "memory", token = null, storageScope = "guest", legacyStorageKey } = {}) {
  const storageKey = gameStorageKey(category, mode, storageScope);
  const [game, setGame] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [scoreStatus, setScoreStatus] = useState("");
  const [scoreAttempt, setScoreAttempt] = useState(0);
  const [gameAttempt, setGameAttempt] = useState(0);
  const scope = useRef(null);
  const requestInFlight = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    scope.current = controller;
    requestInFlight.current = false;
    setGame(null);
    setLoading(true);
    setBusy(false);
    setError("");
    setScoreStatus("");

    const restoreOrStart = async () => {
      const session = sessionStorageValue(storageKey) || (legacyStorageKey && sessionStorageValue(legacyStorageKey));
      if (session) {
        try {
          const response = await axios.get(`/api/game/status/${session}`, requestOptions(controller.signal, token));
          const expectedCategory = mode === "memory" ? category.trim().toLowerCase() : category;
          if (response.data.mode === mode && response.data.category === expectedCategory) return response;
        } catch (err) {
          if (![403, 404].includes(err.response?.status)) throw err;
        }
        sessionStorageValue(storageKey, null);
        if (legacyStorageKey) sessionStorageValue(legacyStorageKey, null);
      }
      return axios.post("/api/game/start", { category, mode }, requestOptions(controller.signal, token));
    };

    restoreOrStart()
      .then(({ data }) => {
        if (!controller.signal.aborted) {
          sessionStorageValue(storageKey, data.session_id);
          if (legacyStorageKey) sessionStorageValue(legacyStorageKey, null);
          setGame(data);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) setError(messageFor(err, "No se pudo iniciar la partida."));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [category, mode, token, storageKey, legacyStorageKey, gameAttempt]);

  const applyUpdate = useCallback((data) => {
    if (data.completed && game && !game.completed) onCelebrate();
    setGame(data);
  }, [game, onCelebrate]);

  useEffect(() => {
    if (!game?.hide_after_ms) return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => {
      axios.get(`/api/game/status/${game.session_id}`, requestOptions(controller.signal, token))
        .then(({ data }) => {
          if (!controller.signal.aborted) applyUpdate(data);
        })
        .catch(() => {
          if (!controller.signal.aborted) setError("No se pudo actualizar el tablero. Sincroniza la partida para continuar.");
        });
    }, game.hide_after_ms + 100);

    return () => {
      window.clearTimeout(timeout);
      controller.abort();
    };
  }, [game, applyUpdate, token]);

  const completed = game?.completed;
  const sessionId = game?.session_id;
  useEffect(() => {
    if (!completed) return;
    const controller = new AbortController();
    setScoreStatus("saving");
    axios.post("/api/scores", { session_id: sessionId, user: "jugador1" }, requestOptions(controller.signal, token))
      .then(() => {
        if (!controller.signal.aborted) setScoreStatus("saved");
      })
      .catch(() => {
        if (!controller.signal.aborted) setScoreStatus("error");
      });
    return () => controller.abort();
  }, [completed, sessionId, scoreAttempt, token]);

  const updateGame = useCallback(async (request, fallback) => {
    if (!game || requestInFlight.current || !scope.current) return;
    const { signal } = scope.current;
    requestInFlight.current = true;
    setBusy(true);
    setError("");
    try {
      const { data } = await request(signal);
      if (!signal.aborted) applyUpdate(data);
    } catch (err) {
      if (!signal.aborted) setError(messageFor(err, fallback));
    } finally {
      if (!signal.aborted) {
        requestInFlight.current = false;
        setBusy(false);
      }
    }
  }, [game, applyUpdate]);

  const flip = useCallback((index) => {
    if (!game || game.completed || game.hide_after_ms || error) return;
    return updateGame(
      (signal) => axios.post("/api/game/flip", { session_id: game.session_id, index }, requestOptions(signal, token)),
      "No se pudo voltear la carta. Sincroniza la partida para continuar.",
    );
  }, [game, error, updateGame, token]);

  const synchronize = useCallback(() => updateGame(
    (signal) => axios.get(`/api/game/status/${game.session_id}`, requestOptions(signal, token)),
    "No se pudo sincronizar la partida.",
  ), [game, updateGame, token]);

  const startNewGame = () => {
    if (requestInFlight.current) return;
    sessionStorageValue(storageKey, null);
    if (legacyStorageKey) sessionStorageValue(legacyStorageKey, null);
    setGameAttempt((value) => value + 1);
  };

  return {
    game, loading, busy, error, scoreStatus, flip, synchronize, startNewGame,
    retryGame: () => setGameAttempt((value) => value + 1),
    retryScore: () => setScoreAttempt((value) => value + 1),
  };
}
