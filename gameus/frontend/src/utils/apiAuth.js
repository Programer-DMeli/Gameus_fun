export function authorization(token) {
  return { Authorization: `Bearer ${token}` };
}

export function requestOptions(signal, token) {
  return token ? { signal, headers: authorization(token) } : { signal };
}
