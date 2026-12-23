import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { messageFor } from "../utils/apiErrors";
import { authorization } from "../utils/apiAuth";

export function useSavedWords(account) {
  const token = account?.token;
  const activeToken = useRef(token);
  activeToken.current = token;
  const locks = useRef(new Set());
  const [words, setWords] = useState([]);
  const [dataToken, setDataToken] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(new Set());
  const [revision, setRevision] = useState(0);
  const retry = () => setRevision(value => value + 1);

  useEffect(() => {
    const controller = new AbortController();
    setError("");
    if (!token) {
      setWords([]);
      setDataToken(null);
      setLoading(false);
      return () => controller.abort();
    }
    setLoading(true);
    axios.get("/api/vocabulary/saved", { headers: authorization(token), signal: controller.signal })
      .then(({ data }) => {
        if (!controller.signal.aborted) {
          setWords(data);
          setDataToken(token);
        }
      })
      .catch(err => {
        if (!controller.signal.aborted) setError(messageFor(err, "No pudimos cargar tus palabras guardadas."));
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [token, revision]);

  const change = async (word, shouldSave, session = account) => {
    if (!session) return;
    const id = `${session.token}:${word.id}`;
    if (locks.current.has(id)) return;
    locks.current.add(id);
    setBusy(previous => new Set(previous).add(word.id));
    setError("");
    try {
      const config = { headers: authorization(session.token) };
      if (shouldSave) {
        await axios.post("/api/vocabulary/saved", { word_id: word.id }, config);
      } else {
        await axios.delete(`/api/vocabulary/saved/${word.id}`, config);
      }
      if (activeToken.current === session.token) {
        setWords(previous => shouldSave
          ? [word, ...previous.filter(item => item.id !== word.id)]
          : previous.filter(item => item.id !== word.id));
      }
      retry();
    } catch (err) {
      if (activeToken.current === session.token) setError(messageFor(err, "No pudimos actualizar tus palabras guardadas."));
    } finally {
      locks.current.delete(id);
      setBusy(previous => {
        const next = new Set(previous);
        next.delete(word.id);
        return next;
      });
    }
  };

  const visibleWords = token && dataToken === token ? words : [];
  return { words: visibleWords, savedIds: new Set(visibleWords.map(word => word.id)),
    loading: loading || Boolean(token && dataToken !== token && !error), error, busy, change, retry };
}
