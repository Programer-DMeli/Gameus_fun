import { useEffect, useState } from "react";

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${String(minutes).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;
}

export default function GameTimer({ seconds, completed, sessionId }) {
  const [elapsed, setElapsed] = useState(seconds);

  useEffect(() => {
    setElapsed(seconds);
    if (completed) return;
    const sampleTime = Date.now();
    const timer = window.setInterval(() => {
      setElapsed(seconds + Math.floor((Date.now() - sampleTime) / 1000));
    }, 250);
    return () => window.clearInterval(timer);
  }, [seconds, completed, sessionId]);

  return <span role="timer" aria-live="off">{formatTime(completed ? seconds : elapsed)}</span>;
}
