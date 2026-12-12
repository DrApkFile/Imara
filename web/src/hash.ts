export function hashHex(hash: string) {
  if (/^[a-fA-F0-9]{64}$/.test(hash)) return hash.toUpperCase();
  const bytes = Uint8Array.from(atob(hash), (c) => c.charCodeAt(0));
  if (bytes.length !== 32) throw Error("Unrecognised transaction hash");
  return Array.from(bytes, (n) => n.toString(16).padStart(2, "0"))
    .join("")
    .toUpperCase();
}
export function hashBase64(hash: string) {
  const hex = hashHex(hash);
  return btoa(String.fromCharCode(...hex.match(/../g)!.map((n) => parseInt(n, 16))));
}
