export function sessionStorageValue(key, value) {
  try {
    if (value === undefined) return sessionStorage.getItem(key);
    if (value === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, value);
  } catch {
    // El juego sigue disponible si el navegador restringe el almacenamiento.
  }
  return null;
}

export function gameStorageKey(category, mode, scope = "guest") {
  if (mode === "vocabulary") return `gameus:vocabulary:${scope}:${category}`;
  return scope === "guest" ? `gameus:memory:${category}` : `gameus:memory:${scope}:${category}`;
}

export function riddleStorageKey(id, scope = "guest") {
  return scope === "guest" ? `gameus:riddle:${id}` : `gameus:riddle:${scope}:${id}`;
}
