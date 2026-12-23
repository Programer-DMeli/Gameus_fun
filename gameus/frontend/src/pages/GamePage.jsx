import { useRef } from "react";
import { ArrowLeft, ArrowRight, BookOpen, CheckCircle2, CircleAlert, Clock3, Layers3, RotateCcw, Sparkles, Trophy } from "lucide-react";
import { Link } from "react-router-dom";
import GameBoard from "../components/GameBoard";
import GameTimer from "../components/GameTimer";
import { categoryInfo } from "../components/CategorySelector";
import useMemoryGame from "../hooks/useMemoryGame";

function feedbackMessage(game, matchedPairs) {
  if (game.completed) return "¡Partida completada! Encontraste todas las parejas.";
  if (game.hide_after_ms) return "Estas cartas son diferentes. Inténtalo de nuevo.";
  if (game.cards.some((card) => card.flipped && !card.matched)) return "Selecciona la segunda carta.";
  if (matchedPairs > 0) return `${matchedPairs} de ${game.cards.length / 2} parejas encontradas. Selecciona otra carta.`;
  if (game.moves > 0) return "Prueba con otras dos cartas.";
  return "Selecciona una carta para empezar.";
}

function RestartDialog({ dialogRef, triggerRef, onRestart }) {
  const close = () => dialogRef.current.close();

  return (
    <dialog ref={dialogRef} className="restart-dialog surface" aria-labelledby="restart-title"
      aria-describedby="restart-description" onClose={() => triggerRef.current?.focus()}>
      <span className="section-icon tone-lavender"><RotateCcw size={25} aria-hidden="true" /></span>
      <h2 id="restart-title">¿Iniciar una nueva partida?</h2>
      <p id="restart-description">Empezarás con una baraja nueva y se perderán los movimientos de esta partida.</p>
      <div className="dialog-actions">
        <button type="button" className="secondary-button" onClick={close} autoFocus>Continuar jugando</button>
        <button type="button" className="primary-button" onClick={() => { close(); onRestart(); }}>Nueva partida</button>
      </div>
    </dialog>
  );
}

function GameOverview({ game }) {
  const matchedPairs = game.cards.filter((card) => card.matched).length / 2;
  const totalPairs = game.cards.length / 2;

  return (
    <aside className="game-overview surface" aria-label="Resumen de la partida">
      <h2>Tu partida</h2>
      <div className="game-stats">
        <div className="game-stat">
          <span className="stat-icon"><Layers3 size={20} strokeWidth={1.8} aria-hidden="true" /></span>
          <div><span className="stat-label">Movimientos</span><strong>{game.moves}</strong></div>
        </div>
        <div className="game-stat">
          <span className="stat-icon"><Clock3 size={20} strokeWidth={1.8} aria-hidden="true" /></span>
          <div><span className="stat-label">Tiempo</span><strong><GameTimer seconds={game.time_elapsed} completed={game.completed} sessionId={game.session_id} /></strong></div>
        </div>
      </div>
      <div className="progress-section">
        <div className="progress-label"><span>Parejas encontradas</span><strong>{matchedPairs}/{totalPairs}</strong></div>
        <progress value={matchedPairs} max={totalPairs} aria-label="Parejas encontradas" />
      </div>
      <div className={`game-feedback${game.completed ? " game-feedback-success" : ""}`} role="status" aria-live="polite">
        {game.completed ? <Trophy size={23} aria-hidden="true" /> : <Sparkles size={21} aria-hidden="true" />}
        <p>{feedbackMessage(game, matchedPairs)}</p>
      </div>
    </aside>
  );
}

function GameActions({ game, scoreStatus, retryScore, startNewGame, restartRef, openRestart, busy, backTo, moreLabel }) {
  return (
    <div className="game-actions surface">
      {game.completed ? (
        <div className="victory-actions">
          <div className="score-feedback" data-error={scoreStatus === "error"} role="status">
            {scoreStatus === "saving" && <span>Guardando puntuación…</span>}
            {scoreStatus === "saved" && <><CheckCircle2 size={18} aria-hidden="true" /> Puntuación guardada</>}
            {scoreStatus === "error" && <span>No se pudo guardar la puntuación.</span>}
          </div>
          {scoreStatus === "error" && <button className="primary-button" onClick={retryScore}>Reintentar guardar</button>}
          {scoreStatus === "saved" && <button className="primary-button" onClick={startNewGame}><RotateCcw size={17} aria-hidden="true" /> Jugar de nuevo</button>}
          <Link className="secondary-button" to={backTo}>{moreLabel} <ArrowRight size={18} aria-hidden="true" /></Link>
        </div>
      ) : (
        <button ref={restartRef} type="button" className="secondary-button restart-button" disabled={busy} onClick={openRestart}>
          <RotateCcw size={17} aria-hidden="true" /> Reiniciar partida
        </button>
      )}
    </div>
  );
}

export default function GamePage({ category, onCelebrate, mode = "memory", token = null, storageScope = "guest", legacyStorageKey,
  title, backTo = "/memoria", backLabel = "Volver a categorías", headerContent, renderMatchedWords, onNewGame }) {
  const vocabulary = mode === "vocabulary";
  const memory = useMemoryGame(category, onCelebrate, { mode, token, storageScope, legacyStorageKey });
  const { game, loading, busy, error, scoreStatus, flip, synchronize, startNewGame, retryGame, retryScore } = memory;
  const { name, icon: Icon, tone } = vocabulary
    ? { name: title || "Practicar vocabulario", icon: BookOpen, tone: "teal" } : categoryInfo(category);
  const dialogRef = useRef(null);
  const restartRef = useRef(null);
  const restart = () => {
    if (!onNewGame?.()) startNewGame();
    document.getElementById("page-title")?.focus({ preventScroll: true });
  };

  return (
    <section className="section-page game-page" aria-labelledby="page-title">
      <Link to={backTo} className="back-link"><ArrowLeft size={18} aria-hidden="true" /> {backLabel}</Link>
      <div className="section-heading game-heading">
        <span className={`section-icon tone-${tone}`}><Icon size={27} strokeWidth={1.8} aria-hidden="true" /></span>
        <div>
          <h1 id="page-title" tabIndex={-1}>{name}</h1>
          <p>{vocabulary ? "Empareja cada palabra con su significado." : "Encuentra las parejas de memoria visual."}</p>
        </div>
      </div>
      {headerContent}
      {loading && <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Preparando partida…</div>}
      {error && (
        <div className="game-error surface" role="alert">
          <CircleAlert size={24} aria-hidden="true" />
          <div><h2>No pudimos actualizar la partida</h2><p>{error}</p></div>
          <button className="secondary-button" disabled={loading || busy} onClick={game ? synchronize : retryGame}>
            {game ? "Sincronizar partida" : "Reintentar"}
          </button>
        </div>
      )}
      {game && (
        <div className={`game-layout${vocabulary ? " vocabulary-game-layout" : ""}`}>
          <GameOverview game={game} />
          <div className="board-panel surface">
            <div className="board-title"><h2>Tablero</h2><span>{game.cards.length} cartas</span></div>
            <GameBoard cards={game.cards} mode={mode} onFlip={flip} disabled={busy || !!game.hide_after_ms || game.completed || !!error} />
          </div>
          {renderMatchedWords && renderMatchedWords(game.matched_word_ids)}
          <GameActions game={game} busy={busy} scoreStatus={scoreStatus} retryScore={retryScore}
            backTo={backTo} moreLabel={vocabulary ? "Más palabras" : "Más categorías"}
            startNewGame={restart} restartRef={restartRef} openRestart={() => dialogRef.current.showModal()} />
        </div>
      )}
      <RestartDialog dialogRef={dialogRef} triggerRef={restartRef} onRestart={restart} />
    </section>
  );
}
