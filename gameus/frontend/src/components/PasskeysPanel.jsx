import { useEffect, useRef, useState } from "react";
import { KeyRound, Plus, ShieldCheck, Trash2 } from "lucide-react";
import axios from "axios";
import { authorization } from "../utils/apiAuth";
import { messageFor } from "../utils/apiErrors";

function decode(value) {
  const base64 = value.replace(/-/g, "+").replace(/_/g, "/");
  return Uint8Array.from(atob(base64.padEnd(Math.ceil(base64.length / 4) * 4, "=")), character => character.charCodeAt(0));
}

function encode(value) {
  return btoa(Array.from(new Uint8Array(value), byte => String.fromCharCode(byte)).join(""))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function creationOptions(options) {
  if (typeof PublicKeyCredential.parseCreationOptionsFromJSON === "function") {
    return PublicKeyCredential.parseCreationOptionsFromJSON(options);
  }
  return {
    ...options,
    challenge: decode(options.challenge),
    user: { ...options.user, id: decode(options.user.id) },
    excludeCredentials: options.excludeCredentials?.map(credential => ({ ...credential, id: decode(credential.id) })),
  };
}

function serializeCredential(credential) {
  if (typeof credential.toJSON === "function") return credential.toJSON();
  return {
    id: credential.id,
    rawId: encode(credential.rawId),
    type: credential.type,
    authenticatorAttachment: credential.authenticatorAttachment,
    response: {
      clientDataJSON: encode(credential.response.clientDataJSON),
      attestationObject: encode(credential.response.attestationObject),
      transports: credential.response.getTransports?.(),
    },
  };
}

function formatDate(value) {
  return new Intl.DateTimeFormat("es", { dateStyle: "medium" }).format(new Date(value));
}

export default function PasskeysPanel({ account }) {
  const [keys, setKeys] = useState(null);
  const [loadingError, setLoadingError] = useState("");
  const [revision, setRevision] = useState(0);
  const [action, setAction] = useState(null);
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");
  const dialogRef = useRef(null);
  const opener = useRef(null);
  const supported = Boolean(window.isSecureContext && window.PublicKeyCredential && navigator.credentials?.create);

  useEffect(() => {
    const controller = new AbortController();
    setLoadingError("");
    axios.get("/api/auth/passkeys", { headers: authorization(account.token), signal: controller.signal })
      .then(({ data }) => { if (!controller.signal.aborted) setKeys(data); })
      .catch(err => {
        if (!controller.signal.aborted) setLoadingError(messageFor(err, "No pudimos cargar tus llaves de acceso."));
      });
    return () => controller.abort();
  }, [account.token, revision]);

  const open = key => {
    opener.current = document.activeElement;
    setName("");
    setPassword("");
    setError("");
    setAction(key ? { type: "revoke", key } : { type: "register" });
    dialogRef.current.showModal();
  };

  const close = () => {
    setPassword("");
    setError("");
    setAction(null);
    const target = opener.current;
    if (target?.isConnected && !target.disabled) target.focus();
    else document.getElementById("passkeys-title")?.focus();
  };

  const submit = async event => {
    event.preventDefault();
    if (!action || busy) return;
    setBusy(true);
    setError("");
    setFeedback("");
    const config = { headers: authorization(account.token) };
    try {
      if (action.type === "register") {
        const { data } = await axios.post("/api/auth/passkeys/options", { name, password }, config);
        setPassword("");
        const credential = await navigator.credentials.create({ publicKey: creationOptions(data.public_key) });
        if (!credential) throw new DOMException("Registration cancelled", "NotAllowedError");
        await axios.post("/api/auth/passkeys/verify", {
          registration_id: data.registration_id, credential: serializeCredential(credential),
        }, config);
        setFeedback("Llave de acceso registrada.");
      } else {
        await axios.post(`/api/auth/passkeys/${action.key.id}/revoke`, { password }, config);
        setFeedback("Llave de acceso revocada.");
      }
      setRevision(value => value + 1);
      dialogRef.current.close();
    } catch (err) {
      setError(err.name === "NotAllowedError"
        ? "Se canceló la confirmación en tu dispositivo. Puedes volver a intentarlo."
        : messageFor(err, "No pudimos completar la operación de WebAuthn. Inténtalo de nuevo."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="surface passkeys-panel" aria-labelledby="passkeys-title">
      <div className="passkeys-heading">
        <div className="passkeys-title-group">
          <span className="section-icon tone-teal"><KeyRound size={23} aria-hidden="true" /></span>
          <div>
            <h2 id="passkeys-title" tabIndex={-1}>Llaves de acceso</h2>
            <p>Registra y gestiona las credenciales WebAuthn de tu cuenta para el futuro acceso con passkeys.</p>
          </div>
        </div>
        <button className="secondary-button" onClick={() => open(null)} disabled={!supported}>
          <Plus size={18} aria-hidden="true" /> Registrar llave
        </button>
      </div>
      {!supported && <p>El registro requiere un navegador compatible y un origen seguro.</p>}
      {feedback && <p className="passkey-success" role="status"><ShieldCheck size={18} aria-hidden="true" /> {feedback}</p>}
      {loadingError ? (
        <div className="progress-inline-error" role="alert">
          <p>{loadingError}</p><button className="secondary-button" onClick={() => setRevision(value => value + 1)}>Reintentar</button>
        </div>
      ) : keys === null ? <p role="status">Cargando llaves…</p> : keys.length === 0 ? (
        <p className="passkeys-empty">Aún no tienes llaves registradas.</p>
      ) : (
        <ul className="passkey-list">
          {keys.map(key => (
            <li key={key.id} className="passkey-item">
              <span className="passkey-item-icon"><KeyRound size={19} aria-hidden="true" /></span>
              <div className="passkey-name"><strong>{key.name}</strong><p>{key.revoked_at ? `Revocada el ${formatDate(key.revoked_at)}` : `Registrada el ${formatDate(key.created_at)}`}</p></div>
              {key.revoked_at ? <span className="passkey-state">Revocada</span> : (
                <button className="secondary-button" aria-label={`Revocar llave ${key.name}`} onClick={() => open(key)}>
                  <Trash2 size={16} aria-hidden="true" /> Revocar
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      <dialog ref={dialogRef} className="dictionary-auth-dialog surface" aria-labelledby="passkey-dialog-title" aria-describedby="passkey-dialog-description"
        onClose={close} onCancel={event => { if (busy) event.preventDefault(); }}>
        <span className="section-icon tone-teal"><KeyRound size={26} aria-hidden="true" /></span>
        <h2 id="passkey-dialog-title">{action?.type === "revoke" ? "Revocar llave de acceso" : "Registrar llave de acceso"}</h2>
        <p id="passkey-dialog-description">{action?.type === "revoke"
          ? `Confirma tu contraseña para revocar «${action.key.name}».`
          : "Confirma tu contraseña y sigue la solicitud de verificación de tu dispositivo."}</p>
        <form onSubmit={submit} className="dictionary-auth-form">
          {action?.type === "register" && <label>Nombre de la llave
            <input value={name} onChange={event => setName(event.target.value)} maxLength={80} required disabled={busy} placeholder="Ej. Mi portátil" />
          </label>}
          <label>Contraseña actual
            <input type="password" autoComplete="current-password" required maxLength={1024} value={password}
              aria-invalid={error ? true : undefined} aria-describedby={error ? "passkey-error" : undefined}
              onChange={event => { setPassword(event.target.value); setError(""); }} disabled={busy} />
          </label>
          {error && <p id="passkey-error" className="dictionary-auth-error" role="alert">{error}</p>}
          <button className="primary-button" disabled={busy} type="submit">
            {busy ? "Confirmando…" : action?.type === "revoke" ? "Confirmar revocación" : "Registrar y verificar"}
          </button>
          <button className="secondary-button" type="button" disabled={busy} onClick={() => dialogRef.current.close()}>Cancelar</button>
        </form>
      </dialog>
    </section>
  );
}
