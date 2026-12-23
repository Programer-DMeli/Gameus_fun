import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, Bookmark, CheckCircle2,
  CircleAlert, Languages, Layers3, Sparkles,
} from "lucide-react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import axios from "axios";
import dictionaryCover from "../assets/covers/diccionario.webp";
import { DictionaryAccountBar } from "../components/DictionaryAccount";
import { useSavedWords } from "../hooks/useDictionaryAccount";
import { useAccount } from "../account/AccountProvider";
import useActivityIdentity from "../account/useActivityIdentity";
import { gameStorageKey, sessionStorageValue } from "../utils/gameStorage";
import { messageFor } from "../utils/apiErrors";
import GamePage from "./GamePage";

const languages = { es: "Español", en: "Inglés" };
const levels = { basico: "Básico", intermedio: "Intermedio" };

function useVocabularyData(path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    setData(null);
    setError("");
    axios.get(path, { signal: controller.signal })
      .then(({ data }) => { if (!controller.signal.aborted) setData(data); })
      .catch(err => {
        if (!controller.signal.aborted) setError(messageFor(err, "No pudimos cargar el contenido del diccionario."));
      });
    return () => controller.abort();
  }, [path, attempt]);

  return { data, error, loading: Boolean(path && data === null && !error), retry: () => setAttempt(value => value + 1) };
}

function LoadingOrError({ error, retry, label = "Cargando diccionario…" }) {
  return error ? (
    <div className="state-panel surface" role="alert">
      <CircleAlert size={29} aria-hidden="true" />
      <h2>No pudimos cargar el contenido</h2><p>{error}</p>
      <button className="primary-button" onClick={retry}>Reintentar</button>
    </div>
  ) : (
    <div className="state-panel surface" role="status"><span className="spinner" aria-hidden="true" /> {label}</div>
  );
}

function DictionaryHeading({ title, description, cover = false, backTo = "/", backLabel = "Volver a inicio" }) {
  return (
    <>
      <Link to={backTo} className="back-link"><ArrowLeft size={18} aria-hidden="true" /> {backLabel}</Link>
      <div className="section-heading dictionary-heading">
        <div>
          <span className="section-icon tone-teal"><BookOpen size={27} strokeWidth={1.8} aria-hidden="true" /></span>
          <h1 id="page-title" tabIndex={-1}>{title}</h1>
          <p>{description}</p>
        </div>
        {cover && <img className="riddle-catalog-cover" src={dictionaryCover} alt="" width="768" height="576" />}
      </div>
    </>
  );
}

function CollectionCard({ collection }) {
  return (
    <Link className="dictionary-collection surface" to={`/diccionario?coleccion=${encodeURIComponent(collection.id)}`}>
      <div className="riddle-card-top">
        <span className={`category-icon tone-${collection.language === "en" ? "blue" : "teal"}`}>
          {collection.language === "en" ? <Languages size={29} strokeWidth={1.7} aria-hidden="true" /> : <BookOpen size={29} strokeWidth={1.7} aria-hidden="true" />}
        </span>
        <span className="riddle-level">{levels[collection.level]}</span>
      </div>
      <div>
        <h2>{collection.title}</h2>
        <p>{collection.description}</p>
      </div>
      <div className="riddle-card-bottom">
        <p>{languages[collection.language]} · {collection.word_count} palabras</p>
        <span className="card-arrow" aria-hidden="true"><ArrowUpRight size={20} /></span>
      </div>
    </Link>
  );
}

function CollectionsPage({ toolbar }) {
  const { data, error, loading, retry } = useVocabularyData("/api/vocabulary/collections");
  return (
    <section className="section-page" aria-labelledby="page-title">
      <DictionaryHeading title="Diccionario dinámico" description="Descubre nuevas palabras, encuentra sus significados y repasa las que más te interesen." cover />
      {toolbar}
      {(loading || error) ? <LoadingOrError error={error} retry={retry} /> : data?.length ? (
        <div className="dictionary-collections">{data.map(collection => <CollectionCard key={collection.id} collection={collection} />)}</div>
      ) : <div className="state-panel surface"><BookOpen size={29} aria-hidden="true" /><h2>Aún no hay colecciones disponibles</h2></div>}
    </section>
  );
}

function WordInfo({ word }) {
  return (
    <dl className="word-info">
      <dt>Definición</dt><dd>{word.definition}</dd>
      <dt>Ejemplo de uso</dt><dd>{word.example}</dd>
    </dl>
  );
}

function SaveWordButton({ word, account, checking, saved, onSave }) {
  const isSaved = Boolean(account && saved.savedIds.has(word.id));
  const busy = saved.busy.has(word.id);
  const label = busy ? `Actualizando… ${word.term}` : isSaved
    ? `Guardada: ${word.term}. Quitar de guardadas` : `Guardar ${word.term}`;
  return (
    <button type="button" className={`secondary-button save-word-button${isSaved ? " word-saved" : ""}`}
      aria-pressed={isSaved} aria-label={label} title={isSaved ? "Quitar de guardadas" : undefined}
      disabled={checking || busy || Boolean(account && saved.loading)}
      onClick={() => onSave(word, !isSaved)}>
      {isSaved ? <CheckCircle2 size={17} aria-hidden="true" /> : <Bookmark size={17} aria-hidden="true" />}
      {busy ? "Actualizando…" : isSaved ? "Guardada" : "Guardar"}
    </button>
  );
}

function WordCard({ word, account, checking, saved, onSave }) {
  return (
    <article className="dictionary-word surface">
      <div className="dictionary-word-header">
        <h2>{word.term}</h2>
        <SaveWordButton word={word} account={account} checking={checking} saved={saved} onSave={onSave} />
      </div>
      <p className="dictionary-meaning">{word.meaning}</p>
      <details className="dictionary-word-detail">
        <summary>Ver ficha</summary>
        <WordInfo word={word} />
      </details>
    </article>
  );
}

function CollectionPage({ collectionId, toolbar, wordActions }) {
  const { data, loading, error, retry } = useVocabularyData(`/api/vocabulary/collections/${encodeURIComponent(collectionId)}`);
  const collection = data?.collection;
  return (
    <section className="section-page" aria-labelledby="page-title">
      <DictionaryHeading title={collection?.title || "Colección de palabras"}
        description={collection ? `${collection.description} · ${levels[collection.level]}` : "Explora las fichas y practica sus significados."}
        backTo="/diccionario" backLabel="Volver a colecciones" />
      {toolbar}
      {(loading || error) ? <LoadingOrError error={error} retry={retry} /> : data && (
        <>
          <div className="dictionary-list-heading">
            <h2>{data.words.length} palabras</h2>
            {data.words.length > 0 && <Link className="primary-button" to={`/diccionario?juego=${encodeURIComponent(collectionId)}`}>
              <Layers3 size={18} aria-hidden="true" /> Practicar colección <ArrowRight size={18} aria-hidden="true" />
            </Link>}
          </div>
          {data.words.length ? <div className="dictionary-word-grid">
            {data.words.map(word => <WordCard key={word.id} word={word} {...wordActions} />)}
          </div> : <div className="state-panel surface"><h2>Esta colección aún no tiene palabras</h2></div>}
        </>
      )}
    </section>
  );
}

function SavedPage({ toolbar, wordActions, openAccount }) {
  const { account, checking, saved } = wordActions;
  return (
    <section className="section-page" aria-labelledby="page-title">
      <DictionaryHeading title="Mis palabras" description="Tu biblioteca personal para volver a practicar cuando quieras."
        backTo="/diccionario" backLabel="Volver a colecciones" />
      {toolbar}
      {checking || (account && saved.loading && !saved.words.length) ? <LoadingOrError label="Cargando palabras…" /> : !account ? (
        <div className="state-panel surface">
          <Bookmark size={30} aria-hidden="true" />
          <h2>Guarda tus palabras favoritas</h2><p>Inicia sesión para acceder a tu biblioteca personal.</p>
          <button className="primary-button" onClick={() => openAccount()}>Iniciar sesión</button>
        </div>
      ) : saved.error && !saved.words.length ? <LoadingOrError error={saved.error} retry={saved.retry} /> : saved.words.length ? (
        <>
          <div className="dictionary-list-heading">
            <h2>{saved.words.length} {saved.words.length === 1 ? "palabra guardada" : "palabras guardadas"}</h2>
            <Link className="primary-button" to="/diccionario?juego=saved"><Layers3 size={18} aria-hidden="true" /> Repasar guardadas <ArrowRight size={18} aria-hidden="true" /></Link>
          </div>
          <div className="dictionary-word-grid">
            {saved.words.map(word => <WordCard key={word.id} word={word} {...wordActions} />)}
          </div>
        </>
      ) : (
        <div className="state-panel surface">
          <Bookmark size={30} aria-hidden="true" />
          <h2>Aún no tienes palabras guardadas</h2><p>Elige palabras de una colección o de una pareja encontrada.</p>
          <Link to="/diccionario" className="primary-button">Explorar colecciones <ArrowRight size={18} aria-hidden="true" /></Link>
        </div>
      )}
    </section>
  );
}

function MatchedWords({ ids, wordActions }) {
  const key = ids.join("|");
  const previousIds = useRef([]);
  const [words, setWords] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const matchedIds = key ? key.split("|") : [];
    const newest = matchedIds.find(id => !previousIds.current.includes(id));
    previousIds.current = matchedIds;
    setSelectedId(current => newest || (matchedIds.includes(current) ? current : matchedIds.at(-1)) || null);
    setError("");
    if (!matchedIds.length) {
      setWords([]);
      return () => controller.abort();
    }
    Promise.all(matchedIds.map(id => axios.get(`/api/vocabulary/words/${id}`, { signal: controller.signal })))
      .then(responses => {
        if (!controller.signal.aborted) setWords(responses.map(response => response.data));
      })
      .catch(err => { if (!controller.signal.aborted) setError(messageFor(err, "No pudimos cargar las fichas.")); });
    return () => controller.abort();
  }, [key, retry]);

  const selected = words.find(word => word.id === selectedId);
  return (
    <aside className="matched-words surface" aria-labelledby="matched-words-title">
      <h2 id="matched-words-title"><Sparkles size={20} aria-hidden="true" /> Palabras encontradas</h2>
      {!ids.length ? <p>Las fichas aparecen cuando emparejas una palabra con su significado.</p> : (
        <>
          {error ? <div role="alert"><p>{error}</p><button className="secondary-button" onClick={() => setRetry(value => value + 1)}>Reintentar</button></div> : selected ? (
            <div className="matched-word-detail">
              <p className="matched-word-term">{selected.term}</p>
              <p className="dictionary-meaning">{selected.meaning}</p>
              <WordInfo word={selected} />
              <SaveWordButton word={selected} {...wordActions} />
            </div>
          ) : <p role="status">Cargando ficha…</p>}
          {words.length > 1 && (
            <div className="matched-word-tabs" aria-label="Fichas encontradas" role="group">
              {words.map(word => <button key={word.id} type="button" aria-pressed={selectedId === word.id}
                onClick={() => setSelectedId(word.id)}>{word.term}</button>)}
            </div>
          )}
        </>
      )}
    </aside>
  );
}

function VocabularyPlay({ collectionId, toolbar, wordActions, onCelebrate, openAccount }) {
  const { account, checking } = wordActions;
  const savedReview = collectionId === "saved";
  const { data, loading, error, retry } = useVocabularyData(savedReview ? null : `/api/vocabulary/collections/${encodeURIComponent(collectionId)}`);
  const { identity, scope, guestWithAccount, adoptAccount } = useActivityIdentity();
  const backTo = savedReview ? "/diccionario?guardadas=1" : `/diccionario?coleccion=${encodeURIComponent(collectionId)}`;
  const backLabel = savedReview ? "Volver a mis palabras" : "Volver a la colección";

  if (checking || loading || error || (savedReview && !account)) {
    return (
      <section className="section-page" aria-labelledby="page-title">
        <DictionaryHeading title="Practicar vocabulario" description="Encuentra las parejas de palabras y significados." backTo={backTo} backLabel={backLabel} />
        {toolbar}
        {savedReview && !account && !checking ? (
          <div className="state-panel surface">
            <Bookmark size={30} aria-hidden="true" /><h2>Inicia sesión para repasar tus palabras</h2>
            <button className="primary-button" onClick={() => openAccount()}>Iniciar sesión</button>
          </div>
        ) : <LoadingOrError error={error} retry={retry} />}
      </section>
    );
  }

  return (
    <GamePage key={scope} category={collectionId} mode="vocabulary" token={identity?.token}
      storageScope={scope}
      legacyStorageKey={identity && `gameus:vocabulary:${encodeURIComponent(identity.email)}:${collectionId}` || undefined}
      title={savedReview ? "Repaso de mis palabras" : data?.collection.title}
      backTo={backTo} backLabel={backLabel} onCelebrate={onCelebrate}
      headerContent={<>{toolbar}{guestWithAccount && <p className="dictionary-guest-note">Esta práctica empezó como invitado. Las palabras que guardes se vincularán a tu cuenta y tu próxima partida también quedará en tu historial personal.</p>}</>}
      onNewGame={() => adoptAccount(owner => {
        sessionStorageValue(gameStorageKey(collectionId, "vocabulary", `user:${owner.id}`), null);
        sessionStorageValue(`gameus:vocabulary:${encodeURIComponent(owner.email)}:${collectionId}`, null);
      })}
      renderMatchedWords={ids => <MatchedWords ids={ids} wordActions={wordActions} />} />
  );
}

export default function DictionaryPage({ onCelebrate }) {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { account, checking, signingOut, openAccount: openGlobalAccount, signOut } = useAccount();
  const saved = useSavedWords(account);
  const collectionId = params.get("coleccion");
  const gameId = params.get("juego");
  const savedPage = params.get("guardadas") === "1";

  const openAccount = (word = null) => {
    openGlobalAccount({ word, onAuthenticated: word ? session => saved.change(word, true, session) : undefined });
  };
  const leaveAccount = async () => {
    if (await signOut()) navigate("/diccionario");
  };
  const onSave = (word, shouldSave) => {
    if (!account) openAccount(word);
    else saved.change(word, shouldSave);
  };

  const wordActions = { account, checking, saved, onSave };
  const toolbar = <DictionaryAccountBar account={account} checking={checking}
    savedError={saved.error} savedRetry={saved.retry} savedPage={savedPage || gameId === "saved"}
    openAccount={openAccount} signOut={leaveAccount} signingOut={signingOut} />;

  return (
    <>
      {gameId && checking ? (
        <section className="section-page" aria-labelledby="page-title">
          <DictionaryHeading title="Practicar vocabulario" description="Verificando sesión…" backTo="/diccionario" backLabel="Volver a colecciones" />
          <LoadingOrError />
        </section>
      ) : gameId ? (
        <VocabularyPlay key={gameId === "saved" ? `${gameId}:${account?.id || "guest"}` : gameId}
          collectionId={gameId} toolbar={toolbar} wordActions={wordActions} onCelebrate={onCelebrate} openAccount={openAccount} />
      ) : savedPage ? (
        <SavedPage toolbar={toolbar} wordActions={wordActions} openAccount={openAccount} />
      ) : collectionId ? (
        <CollectionPage key={collectionId} collectionId={collectionId} toolbar={toolbar} wordActions={wordActions} />
      ) : <CollectionsPage toolbar={toolbar} />}
    </>
  );
}
