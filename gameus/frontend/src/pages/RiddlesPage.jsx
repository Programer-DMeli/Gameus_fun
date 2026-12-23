import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft, ArrowRight, ArrowUpRight, Check, CircleAlert, CircleCheck,
  Lightbulb, ListOrdered, Puzzle, RotateCcw, Search, Shapes, X,
} from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import axios from "axios";
import riddlesCover from "../assets/covers/acertijos.webp";
import useRiddleAttempt from "../hooks/useRiddleAttempt";
import { useAccount } from "../account/AccountProvider";
import useActivityIdentity from "../account/useActivityIdentity";
import { riddleStorageKey, sessionStorageValue } from "../utils/gameStorage";
import { messageFor } from "../utils/apiErrors";

const topics = {
  logica: { label: "Lógica", icon: Lightbulb, tone: "lavender" },
  patrones: { label: "Patrones", icon: Shapes, tone: "teal" },
  secuencias: { label: "Secuencias", icon: ListOrdered, tone: "blue" },
  deduccion: { label: "Deducción", icon: Search, tone: "amber" },
};

const difficulties = { basico: "Básico", intermedio: "Intermedio" };

function RiddleCard({ riddle }) {
  const { label, icon: Icon, tone } = topics[riddle.topic];
  return (
    <Link className="riddle-card surface" to={`/acertijos?reto=${encodeURIComponent(riddle.id)}`}>
      <div className="riddle-card-top">
        <span className={`category-icon tone-${tone}`}><Icon size={29} strokeWidth={1.7} aria-hidden="true" /></span>
        <span className="riddle-level">{difficulties[riddle.difficulty]}</span>
      </div>
      <h2>{riddle.title}</h2>
      <div className="riddle-card-bottom">
        <p>{label}</p>
        <span className="card-arrow" aria-hidden="true"><ArrowUpRight size={20} /></span>
      </div>
    </Link>
  );
}

function Catalog() {
  const [riddles, setRiddles] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    setRiddles(null);
    setError("");
    axios.get("/api/riddles", { signal: controller.signal })
      .then(({ data }) => { if (!controller.signal.aborted) setRiddles(data); })
      .catch(err => {
        if (!controller.signal.aborted) setError(messageFor(err, "No pudimos cargar el catálogo de acertijos."));
      });
    return () => controller.abort();
  }, [retry]);

  const filtered = riddles?.filter(riddle =>
    (!topic || riddle.topic === topic) && (!difficulty || riddle.difficulty === difficulty)
  );

  return (
    <section className="section-page" aria-labelledby="page-title">
      <Link to="/" className="back-link"><ArrowLeft size={18} aria-hidden="true" /> Volver a inicio</Link>
      <div className="section-heading riddle-catalog-heading">
        <div>
          <span className="section-icon tone-amber"><Puzzle size={27} strokeWidth={1.8} aria-hidden="true" /></span>
          <h1 id="page-title" tabIndex={-1}>Acertijos</h1>
          <p>Pon a prueba tu ingenio y descubre la explicación de cada reto.</p>
        </div>
        <img className="riddle-catalog-cover" src={riddlesCover} alt="" width="768" height="576" />
      </div>

      {error && (
        <div className="state-panel surface" role="alert">
          <CircleAlert size={29} aria-hidden="true" />
          <h2>No pudimos cargar los retos</h2>
          <p>{error}</p>
          <button className="primary-button" onClick={() => setRetry(value => value + 1)}>Reintentar</button>
        </div>
      )}
      {!error && riddles === null && (
        <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Cargando acertijos…</div>
      )}
      {filtered && (
        <>
          <div className="riddle-filters surface">
            <label> Tema
              <select value={topic} onChange={event => setTopic(event.target.value)}>
                <option value="">Todos los temas</option>
                {Object.entries(topics).map(([id, { label }]) => <option key={id} value={id}>{label}</option>)}
              </select>
            </label>
            <label> Dificultad
              <select value={difficulty} onChange={event => setDifficulty(event.target.value)}>
                <option value="">Todos los niveles</option>
                {Object.entries(difficulties).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
              </select>
            </label>
            <p className="riddle-count" role="status">{filtered.length} {filtered.length === 1 ? "reto disponible" : "retos disponibles"}</p>
          </div>
          {filtered.length > 0 ? (
            <div className="riddle-grid">
              {filtered.map(riddle => <RiddleCard key={riddle.id} riddle={riddle} />)}
            </div>
          ) : (
            <div className="state-panel surface">
              <Puzzle size={29} aria-hidden="true" />
              <h2>No hay retos con estos filtros</h2>
              <button className="secondary-button" onClick={() => { setTopic(""); setDifficulty(""); }}>Ver todos los retos</button>
            </div>
          )}
        </>
      )}
    </section>
  );
}

function ChoiceForm({ riddle, busy, error, onAnswer }) {
  const [selected, setSelected] = useState("");

  return (
    <form className="riddle-form" onSubmit={event => { event.preventDefault(); if (selected && !busy) onAnswer(selected); }}>
      <fieldset disabled={busy}>
        <legend>Elige una respuesta</legend>
        <div className="riddle-options">
          {riddle.choices.map((choice, index) => (
            <label className="riddle-option" key={choice.id}>
              <input type="radio" name="answer" value={choice.id} checked={selected === choice.id}
                onChange={() => setSelected(choice.id)} required />
              <span className="choice-letter" aria-hidden="true">{String.fromCharCode(65 + index)}</span>
              <span>{choice.text}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {error && (
        <div className="riddle-answer-error" role="alert"><CircleAlert size={21} aria-hidden="true" /><p>{error}</p></div>
      )}
      <button className="primary-button riddle-submit" type="submit" disabled={!selected} aria-disabled={busy || !selected}>
        {busy ? "Comprobando respuesta…" : error ? "Reintentar respuesta" : "Comprobar respuesta"}
        {!busy && <ArrowRight size={18} aria-hidden="true" />}
      </button>
    </form>
  );
}

function ReviewedChoices({ riddle, result }) {
  return (
    <ul className="riddle-options reviewed-choices" aria-label="Opciones y solución">
      {riddle.choices.map((choice, index) => {
        const correct = choice.id === result.correct_option_id;
        const chosen = choice.id === result.selected_option_id;
        return (
          <li key={choice.id} className={`riddle-option${correct ? " correct-choice" : chosen ? " incorrect-choice" : ""}`}>
            <span className="choice-letter" aria-hidden="true">{String.fromCharCode(65 + index)}</span>
            <span className="reviewed-choice-text">{choice.text}
              {(correct || chosen) && <span className="choice-caption">{correct ? (chosen ? "Tu respuesta · Correcta" : "Respuesta correcta") : "Tu respuesta"}</span>}
            </span>
            {correct ? <Check size={20} aria-hidden="true" /> : chosen ? <X size={20} aria-hidden="true" /> : null}
          </li>
        );
      })}
    </ul>
  );
}

function SolutionPanel({ result, resultRef, onRestart }) {
  if (!result) {
    return (
      <aside className="riddle-solution surface" aria-labelledby="solution-title">
        <span className="section-icon tone-amber"><Lightbulb size={27} strokeWidth={1.7} aria-hidden="true" /></span>
        <h2 id="solution-title">La solución</h2>
        <p>Confirma tu respuesta para descubrir la explicación del acertijo.</p>
      </aside>
    );
  }

  return (
    <aside className="riddle-solution surface" aria-labelledby="solution-title">
      <div className={`riddle-result-heading ${result.is_correct ? "result-correct" : "result-incorrect"}`}>
        {result.is_correct ? <CircleCheck size={27} aria-hidden="true" /> : <Lightbulb size={27} aria-hidden="true" />}
        <h2 id="solution-title" ref={resultRef} tabIndex={-1}>{result.is_correct ? "¡Respuesta correcta!" : "Respuesta incorrecta"}</h2>
      </div>
      <h3>Explicación</h3>
      <p>{result.explanation}</p>
      <p className="riddle-saved"><CircleCheck size={18} aria-hidden="true" /> Intento guardado</p>
      <div className="riddle-result-actions">
        <Link className="primary-button" to="/acertijos">Ver más retos <ArrowRight size={18} aria-hidden="true" /></Link>
        <button className="secondary-button" onClick={onRestart}><RotateCcw size={17} aria-hidden="true" /> Resolver otra vez</button>
      </div>
    </aside>
  );
}

function Challenge({ riddleId, onCelebrate, token, storageScope, guestWithAccount, onNewAttempt }) {
  const { attempt, loading, busy, error, answer, retry, newAttempt } = useRiddleAttempt(riddleId, onCelebrate, { token, storageScope });
  const riddle = attempt?.riddle;
  const resultRef = useRef(null);
  const previous = useRef(null);

  useEffect(() => {
    if (previous.current?.attempt_id === attempt?.attempt_id && !previous.current?.completed && attempt?.completed) {
      resultRef.current?.focus();
    }
    previous.current = attempt;
  }, [attempt]);

  useEffect(() => {
    if (riddle) document.title = `${riddle.title} · Gameus`;
  }, [riddle]);

  const restart = () => {
    if (!onNewAttempt?.()) newAttempt();
    document.getElementById("page-title")?.focus({ preventScroll: true });
  };

  const { label, icon: Icon, tone } = riddle ? topics[riddle.topic] : { icon: Puzzle, tone: "amber" };

  return (
    <section className="section-page riddle-play-page" aria-labelledby="page-title">
      <Link to="/acertijos" className="back-link"><ArrowLeft size={18} aria-hidden="true" /> Volver a acertijos</Link>
      <div className="section-heading game-heading">
        <span className={`section-icon tone-${tone}`}><Icon size={27} strokeWidth={1.8} aria-hidden="true" /></span>
        <div>
          <h1 id="page-title" tabIndex={-1}>{riddle?.title || "Acertijo"}</h1>
          {riddle && <p>{label} · {difficulties[riddle.difficulty]}</p>}
        </div>
      </div>
      {guestWithAccount && <p className="dictionary-guest-note">Este intento empezó como invitado. El próximo quedará registrado en tu cuenta.</p>}
      {loading && <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Preparando reto…</div>}
      {!attempt && error && (
        <div className="state-panel surface" role="alert">
          <CircleAlert size={29} aria-hidden="true" /><h2>No pudimos cargar el acertijo</h2><p>{error}</p>
          <button className="primary-button" onClick={retry}>Reintentar</button>
          <button className="secondary-button" onClick={restart}>Iniciar otro intento</button>
        </div>
      )}
      {attempt && (
        <div className="riddle-play-layout">
          <div className="riddle-question surface">
            <h2>Resuelve el reto</h2>
            <p className="riddle-question-text">{riddle.question}</p>
            {attempt.completed
              ? <ReviewedChoices riddle={riddle} result={attempt.result} />
              : <ChoiceForm key={attempt.attempt_id} riddle={riddle} busy={busy} error={error} onAnswer={answer} />}
          </div>
          <SolutionPanel result={attempt.result} resultRef={resultRef} onRestart={restart} />
        </div>
      )}
    </section>
  );
}

function RiddlePlay({ riddleId, onCelebrate }) {
  const { identity, scope, guestWithAccount, adoptAccount } = useActivityIdentity();
  return <Challenge key={scope} riddleId={riddleId} onCelebrate={onCelebrate}
    token={identity?.token} storageScope={scope} guestWithAccount={guestWithAccount}
    onNewAttempt={() => adoptAccount(account => sessionStorageValue(riddleStorageKey(riddleId, `user:${account.id}`), null))} />;
}

export default function RiddlesPage({ onCelebrate }) {
  const [params] = useSearchParams();
  const riddleId = params.get("reto");
  const { checking } = useAccount();
  if (riddleId && checking) return <section className="section-page"><h1 id="page-title" tabIndex={-1}>Acertijo</h1><div className="state-panel surface" role="status">Verificando sesión…</div></section>;
  return riddleId ? <RiddlePlay key={riddleId} riddleId={riddleId} onCelebrate={onCelebrate} /> : <Catalog />;
}
