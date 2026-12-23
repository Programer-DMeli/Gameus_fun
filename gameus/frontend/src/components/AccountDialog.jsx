import { useEffect, useState } from "react";
import { UserRound } from "lucide-react";
import { messageFor } from "../utils/apiErrors";

export default function AccountDialog({ dialogRef, authenticate, pendingWord, onDone, onClose }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { setError(""); }, [mode]);

  const close = () => {
    setPassword("");
    setError("");
    onClose();
  };

  const submit = async event => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const credentials = mode === "register" ? { email, username, password } : { email, password };
      const session = await authenticate(mode, credentials);
      setPassword("");
      await onDone(session);
    } catch (err) {
      setError(messageFor(err, "No pudimos conectar con tu cuenta. Inténtalo de nuevo."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <dialog ref={dialogRef} className="dictionary-auth-dialog surface" aria-labelledby="account-title" aria-describedby="account-description"
      onClose={close} onCancel={event => { if (busy) event.preventDefault(); }}>
      <span className="section-icon tone-teal"><UserRound size={26} aria-hidden="true" /></span>
      <h2 id="account-title">{mode === "login" ? "Iniciar sesión" : "Crear una cuenta"}</h2>
      <p id="account-description">{pendingWord ? `Guarda «${pendingWord.term}» en tu cuenta para repasarla después.` : "Conserva tus partidas, acertijos y palabras aprendidas en tu cuenta de Gameus."}</p>
      <form onSubmit={submit} className="dictionary-auth-form">
        {mode === "register" && <label>Nombre de usuario
          <input type="text" autoComplete="username" required maxLength={80} value={username} onChange={event => setUsername(event.target.value)} disabled={busy} />
        </label>}
        <label>Correo electrónico
          <input type="email" autoComplete="email" required maxLength={254} value={email} onChange={event => setEmail(event.target.value)} disabled={busy} />
        </label>
        <label>Contraseña
          <input type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} required
            minLength={mode === "register" ? 15 : undefined} maxLength={1024}
            aria-describedby={[mode === "register" && "password-guide", error && "account-error"].filter(Boolean).join(" ") || undefined}
            aria-invalid={error ? true : undefined}
            value={password} onChange={event => { setPassword(event.target.value); setError(""); }} disabled={busy} />
        </label>
        {mode === "register" && <small id="password-guide">Utiliza al menos 15 caracteres.</small>}
        {error && <p id="account-error" className="dictionary-auth-error" role="alert">{error}</p>}
        <button className="primary-button" type="submit" disabled={busy}>{busy ? "Conectando…" : mode === "login" ? "Entrar" : "Crear cuenta"}</button>
      </form>
      <button type="button" className="dictionary-switch-account" disabled={busy}
        onClick={() => setMode(value => value === "login" ? "register" : "login")}>
        {mode === "login" ? "¿Todavía no tienes cuenta? Regístrate" : "Ya tengo una cuenta"}
      </button>
      <button type="button" className="secondary-button dictionary-dialog-cancel" disabled={busy}
        onClick={() => dialogRef.current.close()}>Cancelar</button>
    </dialog>
  );
}
