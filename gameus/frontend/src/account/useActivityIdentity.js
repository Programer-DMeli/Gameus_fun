import { useEffect, useState } from "react";
import { useAccount } from "./AccountProvider";

// Un reto invitado conserva su dueño hasta que se inicie un reto nuevo.
export default function useActivityIdentity() {
  const { account } = useAccount();
  const [ownerId, setOwnerId] = useState(account?.id ?? null);
  const identity = ownerId === account?.id ? account : null;

  useEffect(() => {
    if (ownerId !== null && ownerId !== account?.id) setOwnerId(account?.id ?? null);
  }, [ownerId, account?.id]);

  const adoptAccount = clearNewSession => {
    if (identity || !account) return false;
    clearNewSession(account);
    setOwnerId(account.id);
    return true;
  };

  return {
    identity,
    scope: identity ? `user:${identity.id}` : "guest",
    guestWithAccount: Boolean(!identity && account),
    adoptAccount,
  };
}
