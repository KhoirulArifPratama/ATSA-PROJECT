export function formatDateTime(timestamp) {
  return new Date(timestamp).toLocaleString("id-ID", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function dayKey(date = new Date()) {
  return date.toDateString();
}

export function yesterdayKey() {
  return dayKey(new Date(Date.now() - 86_400_000));
}

export function dailyIndex(length) {
  return Math.floor(Date.now() / 86_400_000) % Math.max(1, length);
}
