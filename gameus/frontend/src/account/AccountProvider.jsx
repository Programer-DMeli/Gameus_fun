import { createContext, useContext, useEffect, useRef, useState } from "react";
import axios from "axios";
import AccountDialog from "../components/AccountDialog";
import { messageFor } from "../utils/apiErrors";
import { sessionStorageValue } from "../utils/gameStorage";
import { authorization } from "../utils/apiAuth";

const ACCOUNT_KEY = "gameus:account:token";
const AccountContext = createContext(null);

export function useAccount() {
  return useContext(AccountContext);
}

export default function AccountProvider({ children }) {
  const [account, setAccount] = useState(null);
  const [checking, setChecking] = useState(true);
  const [accountError, setAccountError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const [intent, setIntent] = useState(null);
  const dialogRef = useRef(null);
  const opener = useRef(null);
  const logoutInFlight = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    const token = sessionStorageValue(ACCOUNT_KEY);
    if (!token) {
      setChecking(false);
      return () => controller.abort();
    }
    axios.get("/api/auth/me", { headers: authorization(token), signal: controller.signal })
      .then(({ data }) => {
        if (!controller.signal.aborted) setAccount({ token, ...data });
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        sessionStorageValue(ACCOUNT_KEY, null);
        setAccountError(messageFor(err, "No pudimos verificar tu sesión. Inicia sesión de nuevo."));
      })
      .finally(() => { if (!controller.signal.aborted) setChecking(false); });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!account) return;
    const remaining = Math.max(0, new Date(account.exp).getTime() - Date.now());
    const timer = window.setTimeout(() => {
      sessionStorageValue(ACCOUNT_KEY, null);
      setAccount(null);
      setAccountError("La sesión ha expirado. Inicia sesión de nuevo.");
    }, remaining);
    return () => window.clearTimeout(timer);
  }, [account]);

  const authenticate = async (mode, credentials) => {
    const { data } = await axios.post(`/api/auth/${mode}`, credentials);
    const token = data.access_token;
    const { data: identity } = await axios.get("/api/auth/me", { headers: authorization(token) });
    const session = { token, ...identity };
    sessionStorageValue(ACCOUNT_KEY, token);
    setAccount(session);
    setAccountError("");
    return session;
  };

  const signOut = async () => {
    if (logoutInFlight.current) return false;
    logoutInFlight.current = true;
    setSigningOut(true);
    setAccountError("");
    try {
      if (account) await axios.post("/api/auth/logout", null, { headers: authorization(account.token) });
      sessionStorageValue(ACCOUNT_KEY, null);
      setAccount(null);
      return true;
    } catch (err) {
      if (err.response?.status === 401) {
        sessionStorageValue(ACCOUNT_KEY, null);
        setAccount(null);
        return true;
      }
      setAccountError(messageFor(err, "No pudimos cerrar tu sesión. Inténtalo de nuevo."));
      return false;
    } finally {
      logoutInFlight.current = false;
      setSigningOut(false);
    }
  };

  const openAccount = (options = {}) => {
    opener.current = document.activeElement;
    setIntent(options);
    if (!dialogRef.current.open) dialogRef.current.showModal();
  };

  const onAuthenticated = async session => {
    const action = intent?.onAuthenticated;
    dialogRef.current.close();
    if (action) await action(session);
  };

  const close = () => {
    setIntent(null);
    if (opener.current?.isConnected && !opener.current.disabled) opener.current.focus();
    else document.getElementById("page-title")?.focus();
  };

  return (
    <AccountContext.Provider value={{ account, checking, accountError, signingOut, openAccount, signOut }}>
      {children}
      <AccountDialog dialogRef={dialogRef} authenticate={authenticate}
        pendingWord={intent?.word} onDone={onAuthenticated} onClose={close} />
    </AccountContext.Provider>
  );
}
