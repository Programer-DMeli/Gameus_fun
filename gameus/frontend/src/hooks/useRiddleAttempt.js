import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { messageFor } from "../utils/apiErrors";
import { riddleStorageKey, sessionStorageValue } from "../utils/gameStorage";
import { requestOptions } from "../utils/apiAuth";

export default function useRiddleAttempt(riddleId, onCelebrate, { token = null, storageScope = "guest" } = {}) {
  const key = riddleStorageKey(riddleId, storageScope);
  const [attempt, setAttempt] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [restart, setRestart] = useState(0);
  const scope = useRef(null);
  const requestInFlight = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    scope.current = controller;
    requestInFlight.current = false;
    setLoading(true);
    setBusy(false);
    setAttempt(null);
    setError("");

    const restoreOrStart = async () => {
      const previousId = sessionStorageValue(key);
      if (previousId) {
        try {
          const response = await axios.get(`/api/riddles/status/${previousId}`, requestOptions(controller.signal, token));
          if (response.data.riddle.id === riddleId) return response;
        } catch (err) {
          if (![403, 404].includes(err.response?.status)) throw err;
        }
        sessionStorageValue(key, null);
      }
      return axios.post("/api/riddles/start", { riddle_id: riddleId }, requestOptions(controller.signal, token));
    };

    restoreOrStart()
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        sessionStorageValue(key, data.attempt_id);
        setAttempt(data);
      })
      .catch(err => {
        if (!controller.signal.aborted) setError(messageFor(err, "No se pudo cargar el acertijo."));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [key, riddleId, restart, token]);

  const answer = async optionId => {
    if (!attempt || attempt.completed || requestInFlight.current) return;
    const { signal } = scope.current;
    requestInFlight.current = true;
    setBusy(true);
    setError("");

    const applyResult = data => {
      if (signal.aborted) return;
      setAttempt(data);
      if (data.completed) onCelebrate();
    };

    try {
      const { data } = await axios.post("/api/riddles/answer", {
        attempt_id: attempt.attempt_id,
        option_id: optionId,
      }, requestOptions(signal, token));
      applyResult(data);
    } catch (err) {
      if (signal.aborted) return;
      // La respuesta pudo guardarse aunque la solicitud perdiera la conexión.
      try {
        const { data } = await axios.get(`/api/riddles/status/${attempt.attempt_id}`, requestOptions(signal, token));
        if (data.completed) {
          applyResult(data);
          return;
        }
      } catch {
        // El botón de respuesta permite reintentar cuando se recupere el servicio.
      }
      if (!signal.aborted) setError(messageFor(err, "No pudimos confirmar tu respuesta. Inténtalo de nuevo."));
    } finally {
      if (!signal.aborted) {
        requestInFlight.current = false;
        setBusy(false);
      }
    }
  };

  const retry = () => setRestart(value => value + 1);
  const newAttempt = () => {
    if (requestInFlight.current) return;
    sessionStorageValue(key, null);
    retry();
  };

  return { attempt, loading, busy, error, answer, retry, newAttempt };
}
