import { useEffect, useState } from "react";
import {
  ArrowLeft, ArrowRight, BookOpen, Bookmark, BrainCircuit, Clock3, Layers3, LogOut,
  Puzzle, Trophy, UserRound,
} from "lucide-react";
import { Link } from "react-router-dom";
import axios from "axios";
import progressCover from "../assets/covers/progreso.webp";
import { useAccount } from "../account/AccountProvider";
import PasskeysPanel from "../components/PasskeysPanel";
import { authorization } from "../utils/apiAuth";
import { messageFor } from "../utils/apiErrors";

const PAGE_SIZE = 10;

const modes = {
  memory: { label: "Memoria visual", icon: BrainCircuit, tone: "lavender" },
  vocabulary: { label: "Diccionario", icon: BookOpen, tone: "teal" },
  riddle: { label: "Acertijo", icon: Puzzle, tone: "amber" },
};

function duration(seconds) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remainder = seconds % 60;
  return hours ? `${hours} h ${minutes} min` : minutes ? `${minutes} min ${remainder} s` : `${remainder} s`;
}

function dateLabel(value) {
  return value ? new Intl.DateTimeFormat("es", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "Fecha no registrada";
}

function MetricCards({ summary }) {
  const metrics = [
    { label: "Partidas completadas", value: summary.memory_games + summary.vocabulary_games, detail: `${summary.memory_games} memoria · ${summary.vocabulary_games} vocabulario`, icon: Layers3, tone: "lavender" },
    { label: "Acertijos respondidos", value: summary.riddles_answered, detail: summary.riddles_answered ? `${summary.riddle_accuracy}% de aciertos` : "Aún no hay respuestas", icon: Puzzle, tone: "amber" },
    { label: "Palabras aprendidas", value: summary.words_learned, detail: "En partidas completadas", icon: BookOpen, tone: "teal" },
    { label: "Palabras guardadas", value: summary.words_saved, detail: "En tu biblioteca", icon: Bookmark, tone: "blue" },
  ];
  return (
    <div className="progress-metrics">
      {metrics.map(({ label, value, detail, icon: Icon, tone }) => (
        <article className="surface progress-metric" key={label}>
          <span className={`progress-metric-icon tone-${tone}`}><Icon size={24} strokeWidth={1.8} aria-hidden="true" /></span>
          <h2>{label}</h2><strong>{value}</strong><p>{detail}</p>
        </article>
      ))}
    </div>
  );
}

function ActivityRow({ item }) {
  const { label, icon: Icon, tone } = modes[item.mode];
  return (
    <li className="activity-row">
      <span className={`activity-icon tone-${tone}`}><Icon size={22} strokeWidth={1.75} aria-hidden="true" /></span>
      <div className="activity-description"><strong>{item.title}</strong>
        <p>{label} · {item.completed_at ? <time dateTime={item.completed_at}>{dateLabel(item.completed_at)}</time> : "Fecha no registrada"}</p>
      </div>
      <div className="activity-result">
        {item.mode === "riddle"
          ? <strong className={item.is_correct ? "activity-correct" : "activity-incorrect"}>{item.is_correct ? "Correcto" : "Incorrecto"}</strong>
          : <strong>{item.moves} {item.moves === 1 ? "movimiento" : "movimientos"}</strong>}
        <p>{duration(item.time_seconds)}</p>
      </div>
    </li>
  );
}

function History({ report, loading, error, retry, offset, setOffset }) {
  return (
    <section className="surface progress-history" aria-labelledby="history-title">
      <div className="progress-panel-heading">
        <h2 id="history-title">Historial de actividad</h2>
        <span>{report.history_total} {report.history_total === 1 ? "actividad" : "actividades"}</span>
      </div>
      {error ? (
        <div className="progress-inline-error" role="alert"><p>{error}</p><button className="secondary-button" onClick={retry}>Reintentar</button></div>
      ) : loading ? <div className="progress-loading" role="status"><span className="spinner" aria-hidden="true" /> Cargando historial…</div>
        : report.history.length ? (
          <ul className="activity-list">{report.history.map(item => <ActivityRow key={item.id} item={item} />)}</ul>
        ) : (
          <div className="progress-empty"><Clock3 size={30} aria-hidden="true" /><h3>Tu historial empieza aquí</h3>
            <p>Completa una partida o responde un acertijo para registrar tu primera actividad.</p>
            <Link to="/memoria" className="primary-button">Empezar a jugar <ArrowRight size={17} aria-hidden="true" /></Link>
          </div>
        )}
      {report.history_total > PAGE_SIZE && (
        <div className="history-pagination">
          <button className="secondary-button" disabled={offset === 0 || loading} onClick={() => setOffset(value => value - PAGE_SIZE)}><ArrowLeft size={16} aria-hidden="true" /> Anterior</button>
          <span>Página {Math.floor(offset / PAGE_SIZE) + 1} de {Math.ceil(report.history_total / PAGE_SIZE)}</span>
          <button className="secondary-button" disabled={offset + PAGE_SIZE >= report.history_total || loading} onClick={() => setOffset(value => value + PAGE_SIZE)}>Siguiente <ArrowRight size={16} aria-hidden="true" /></button>
        </div>
      )}
    </section>
  );
}

function BestResults({ results }) {
  return (
    <section className="surface progress-best" aria-labelledby="best-title">
      <h2 id="best-title"><Trophy size={21} aria-hidden="true" /> Mejores marcas</h2>
      {results.length ? (
        <ul className="best-list">{results.map(item => (
          <li key={item.id}><div><strong>{item.title}</strong><p>{modes[item.mode].label}</p></div>
            <div className="activity-result"><strong>{item.moves} mov.</strong><p>{duration(item.time_seconds)}</p></div>
          </li>
        ))}</ul>
      ) : <p>Completa tus primeras partidas para descubrir tus mejores marcas de movimientos y tiempo.</p>}
    </section>
  );
}

function WordHistory({ words, saved = false }) {
  const heading = saved ? "Palabras guardadas" : "Palabras aprendidas";
  const id = saved ? "saved-history-title" : "learned-history-title";
  return (
    <section className="surface progress-words" aria-labelledby={id}>
      <div className="progress-panel-heading"><h2 id={id}>{heading}</h2><span>{words.length} {words.length === 1 ? "palabra" : "palabras"}</span></div>
      {words.length ? <ul className="progress-word-list">{words.map(word => (
        <li key={word.id}><strong>{word.term}</strong><p>{word.meaning}</p></li>
      ))}</ul> : <p>{saved ? "Guarda las palabras que quieras volver a estudiar." : "Completa una partida del diccionario para añadir palabras a tu aprendizaje."}</p>}
      <Link to={saved ? "/diccionario?guardadas=1" : "/diccionario"} className="secondary-button">
        {saved ? "Ver mis palabras" : "Practicar vocabulario"} <ArrowRight size={17} aria-hidden="true" />
      </Link>
    </section>
  );
}

function Dashboard({ account, signingOut, signOut }) {
  const [report, setReport] = useState(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  const retry = () => setRevision(value => value + 1);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");
    axios.get("/api/progress/me", { params: { limit: PAGE_SIZE, offset }, headers: authorization(account.token), signal: controller.signal })
      .then(({ data }) => { if (!controller.signal.aborted) setReport(data); })
      .catch(err => { if (!controller.signal.aborted) setError(messageFor(err, "No pudimos cargar tu progreso.")); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [account.token, offset, revision]);

  return (
    <>
      <div className="surface progress-profile">
        <span className="profile-avatar" aria-hidden="true">{account.username.charAt(0).toUpperCase()}</span>
        <div className="profile-info"><h2>Hola, {account.username}</h2><p>{account.email}</p></div>
        <button className="secondary-button" onClick={signOut} disabled={signingOut}><LogOut size={18} aria-hidden="true" /> {signingOut ? "Cerrando sesión…" : "Cerrar sesión"}</button>
      </div>
      {!report ? (
        error ? <div className="state-panel surface" role="alert"><h2>No pudimos cargar tu progreso</h2><p>{error}</p><button className="primary-button" onClick={retry}>Reintentar</button></div>
          : <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Cargando progreso…</div>
      ) : (
        <>
          <div className="progress-summary-heading"><h2>Tu aprendizaje</h2><span><Clock3 size={18} aria-hidden="true" /> {duration(report.summary.total_time_seconds)} de práctica</span></div>
          <MetricCards summary={report.summary} />
          <div className="progress-dashboard-grid">
            <History report={report} loading={loading} error={error} retry={retry} offset={offset} setOffset={setOffset} />
            <BestResults results={report.best_results} />
          </div>
          <div className="progress-word-grid">
            <WordHistory words={report.learned_words} />
            <WordHistory words={report.saved_words} saved />
          </div>
        </>
      )}
      <PasskeysPanel account={account} />
    </>
  );
}

export default function ProgressPage() {
  const { account, checking, signingOut, openAccount, signOut } = useAccount();
  return (
    <section className="section-page progress-page" aria-labelledby="page-title">
      <Link to="/" className="back-link"><ArrowLeft size={18} aria-hidden="true" /> Volver a inicio</Link>
      <div className="section-heading progress-heading">
        <div>
          <span className="section-icon tone-teal"><Trophy size={27} strokeWidth={1.8} aria-hidden="true" /></span>
          <h1 id="page-title" tabIndex={-1}>Mi progreso</h1>
          <p>Consulta tu actividad y descubre lo que has aprendido.</p>
        </div>
        <img className="riddle-catalog-cover" src={progressCover} alt="" width="768" height="576" />
      </div>
      {checking ? <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> Verificando sesión…</div>
        : account ? <Dashboard key={account.id} account={account} signingOut={signingOut} signOut={signOut} /> : (
          <div className="surface progress-guest">
            <span className="section-icon tone-teal"><UserRound size={27} aria-hidden="true" /></span>
            <h2>Lleva contigo tu aprendizaje</h2>
            <p>Inicia sesión o crea una cuenta para consultar tus partidas, los acertijos respondidos y tu biblioteca de palabras.</p>
            <div className="progress-guest-actions">
              <button className="primary-button" onClick={() => openAccount()}>Iniciar sesión <ArrowRight size={18} aria-hidden="true" /></button>
              <Link to="/memoria" className="secondary-button">Jugar como invitado</Link>
            </div>
          </div>
        )}
    </section>
  );
}
