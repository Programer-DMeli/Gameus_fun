import React from "react";

export default function ScoreBoard({ scores }: { scores: any[] }) {
  return (
    <div className="score-board">
      <h2>Tabla de Clasificación</h2>
      <ul>
        {scores.map((score) => (
          <li key={score.id}>
            {score.user || "Anónimo"}: {score.score} movimientos, {score.time_seconds}s
          </li>
        ))}
      </ul>
    </div>
  );
}