export function initialOf(name) {
  const clean = String(name ?? "").trim();
  return clean ? clean.charAt(0).toUpperCase() : "S";
}

export function truncate(text, max = 20) {
  const value = String(text ?? "");
  return value.length > max ? `${value.slice(0, max)}…` : value;
}
