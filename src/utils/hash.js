/** Hash sederhana untuk memilih hasil demo secara konsisten per file. */
export function hashString(text) {
  let hash = 0;
  const value = String(text ?? "");
  for (let i = 0; i < value.length; i++) {
    hash = (hash * 31 + value.charCodeAt(i)) | 0;
  }
  return Math.abs(hash);
}
