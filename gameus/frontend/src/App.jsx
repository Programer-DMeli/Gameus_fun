import { useCallback, useEffect, useRef, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useSearchParams } from "react-router-dom";
import Header from "./components/Header";
import NeuralBackground from "./components/NeuralBackground";
import Home from "./pages/Home";
import MemoryPage from "./pages/MemoryPage";
import GamePage from "./pages/GamePage";
import RiddlesPage from "./pages/RiddlesPage";
import DictionaryPage from "./pages/DictionaryPage";
import ProgressPage from "./pages/ProgressPage";
import AccountProvider, { useAccount } from "./account/AccountProvider";
import useActivityIdentity from "./account/useActivityIdentity";
import { gameStorageKey, sessionStorageValue } from "./utils/gameStorage";

function MemoryPlay({ category, onCelebrate }) {
  const { identity, scope, guestWithAccount, adoptAccount } = useActivityIdentity();
  return <GamePage key={scope} category={category} onCelebrate={onCelebrate}
    token={identity?.token} storageScope={scope}
    headerContent={guestWithAccount && <p className="dictionary-guest-note">Esta partida empezó como invitado. Tu próxima partida quedará en tu historial personal.</p>}
    onNewGame={() => adoptAccount(account => sessionStorageValue(gameStorageKey(category, "memory", `user:${account.id}`), null))} />;
}

function GameRoute({ onCelebrate }) {
  const [params] = useSearchParams();
  const category = params.get("category");
  const { checking } = useAccount();
  if (category && checking) return <section className="section-page"><h1 id="page-title" tabIndex={-1}>Memoria visual</h1><div className="state-panel surface" role="status">Verificando sesión…</div></section>;
  return category
    ? <MemoryPlay key={category} category={category} onCelebrate={onCelebrate} />
    : <Navigate to="/memoria" replace />;
}

function Layout() {
  const { account, accountError, openAccount } = useAccount();
  const location = useLocation();
  const route = location.pathname + location.search;
  const previousPath = useRef(route);
  const rewardTimeout = useRef(null);
  const [reward, setReward] = useState(false);

  useEffect(() => {
    const title = document.getElementById("page-title");
    document.title = title ? `${title.textContent} · Gameus` : "Gameus";
    if (previousPath.current === route) return;
    previousPath.current = route;
    window.scrollTo(0, 0);
    title?.focus({ preventScroll: true });
  }, [route]);

  useEffect(() => () => window.clearTimeout(rewardTimeout.current), []);

  const celebrate = useCallback(() => {
    window.clearTimeout(rewardTimeout.current);
    setReward(true);
    rewardTimeout.current = window.setTimeout(() => setReward(false), 2000);
  }, []);

  return (
    <>
      <NeuralBackground reward={reward} />
      <a href="#main-content" className="skip-link">Saltar al contenido</a>
      <Header />
      {accountError && (
        <div className="account-session-alert surface" role="alert">
          <p>{accountError}</p>
          {!account && <button className="secondary-button" onClick={() => openAccount()}>Iniciar sesión</button>}
        </div>
      )}
      <main id="main-content" className="site-main" tabIndex={-1}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/memoria" element={<MemoryPage />} />
          <Route path="/game" element={<GameRoute onCelebrate={celebrate} />} />
          <Route path="/acertijos" element={<RiddlesPage onCelebrate={celebrate} />} />
          <Route path="/diccionario" element={<DictionaryPage onCelebrate={celebrate} />} />
          <Route path="/progreso" element={<ProgressPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AccountProvider><Layout /></AccountProvider>
    </BrowserRouter>
  );
}
