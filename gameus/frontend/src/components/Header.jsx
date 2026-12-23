import { useLayoutEffect, useState } from "react";
import { BrainCircuit, LogIn, Monitor, Moon, Sun } from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { useAccount } from "../account/AccountProvider";

const tabs = [
  { path: "/", label: "Inicio" },
  { path: "/memoria", label: "Memoria" },
  { path: "/acertijos", label: "Acertijos" },
  { path: "/diccionario", label: "Diccionario" },
  { path: "/progreso", label: "Progreso" },
];

const themes = [
  { value: "light", label: "Tema claro", icon: Sun },
  { value: "system", label: "Tema del sistema", icon: Monitor },
  { value: "dark", label: "Tema oscuro", icon: Moon },
];

function readTheme() {
  try {
    const saved = localStorage.getItem("gameus:theme");
    return themes.some((theme) => theme.value === saved) ? saved : "system";
  } catch {
    return "system";
  }
}

function ThemeSelector() {
  const [theme, setTheme] = useState(readTheme);

  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("gameus:theme", theme);
    } catch {
      // El selector sigue disponible si el navegador restringe el almacenamiento.
    }
  }, [theme]);

  return (
    <div className="theme-selector" role="group" aria-label="Apariencia">
      {themes.map(({ value, label, icon: Icon }) => (
        <button key={value} type="button" className="theme-button" aria-label={label}
          title={label} aria-pressed={theme === value} onClick={() => setTheme(value)}>
          <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
        </button>
      ))}
    </div>
  );
}

export default function Header() {
  const { pathname } = useLocation();
  const { account, checking, openAccount } = useAccount();
  const activePath = pathname === "/game" ? "/memoria" : pathname;
  const activeIndex = Math.max(0, tabs.findIndex((tab) => tab.path === activePath));

  return (
    <header className="site-header">
      <div className="header-inner">
        <Link to="/" className="brand" aria-label="Gameus, inicio">
          <span className="brand-mark"><BrainCircuit size={25} strokeWidth={1.75} aria-hidden="true" /></span>
          <span>Gameus<span className="brand-dot">.</span></span>
        </Link>
        <nav className="site-nav" aria-label="Navegación principal" data-active={activeIndex}>
          <span className="nav-indicator" aria-hidden="true" />
          {tabs.map(({ path, label }) => (
            <Link key={path} to={path} className="nav-link" aria-current={activePath === path ? "page" : undefined}>
              {label}
            </Link>
          ))}
        </nav>
        <div className="header-actions">
          <ThemeSelector />
          {account ? (
            <Link className="account-header-button account-header-signed" to="/progreso"
              aria-label={`${account.username.charAt(0).toUpperCase()}, cuenta de ${account.username}`} title={account.username}>
              <span aria-hidden="true">{account.username.charAt(0).toUpperCase()}</span>
            </Link>
          ) : (
            <button className="account-header-button" type="button" disabled={checking}
              aria-label="Entrar en tu cuenta" title="Entrar en tu cuenta" onClick={() => openAccount()}>
              <LogIn size={18} aria-hidden="true" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
