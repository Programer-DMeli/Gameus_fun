import { Bookmark, LogIn, LogOut, UserRound } from "lucide-react";
import { Link } from "react-router-dom";

export function DictionaryAccountBar({ account, checking, savedError, savedRetry,
  savedPage, openAccount, signOut, signingOut }) {
  return (
    <div className="dictionary-toolbar surface">
      <nav className="dictionary-tabs" aria-label="Secciones del diccionario">
        <Link to="/diccionario" aria-current={!savedPage ? "page" : undefined}>Colecciones</Link>
        <Link to="/diccionario?guardadas=1" aria-current={savedPage ? "page" : undefined}>
          <Bookmark size={17} aria-hidden="true" /> Mis palabras
        </Link>
      </nav>
      <div className="dictionary-account">
        {checking ? <span role="status">Verificando sesión…</span> : account ? (
          <>
            <span className="dictionary-identity"><UserRound size={17} aria-hidden="true" /> {account.username}</span>
            <button className="secondary-button" disabled={signingOut} onClick={signOut}>
              <LogOut size={16} aria-hidden="true" /> {signingOut ? "Cerrando sesión…" : "Cerrar sesión"}
            </button>
          </>
        ) : (
          <button className="secondary-button" onClick={() => openAccount()}><LogIn size={17} aria-hidden="true" /> Iniciar sesión</button>
        )}
      </div>
      {savedError && (
        <div className="dictionary-toolbar-error" role="alert">
          <p>{savedError}</p>
          {savedError && <button className="secondary-button" onClick={savedRetry}>Actualizar guardadas</button>}
        </div>
      )}
    </div>
  );
}
