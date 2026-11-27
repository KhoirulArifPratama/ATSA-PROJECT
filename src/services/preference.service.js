import { storage } from "@/core/storage";
import { vibrate } from "@/core/dom";

const NAME_KEY = "name";
const HAPTIC_KEY = "haptic";

export const DEFAULT_NAME = "Sahabat Bumi";

export function getName() {
  const value = storage.get(NAME_KEY, "");
  return typeof value === "string" ? value.trim() : "";
}

export function setName(value) {
  storage.set(NAME_KEY, String(value ?? "").slice(0, 20));
}

export function displayName() {
  return getName() || DEFAULT_NAME;
}

export function getHaptic() {
  return storage.get(HAPTIC_KEY, true) !== false;
}

export function setHaptic(enabled) {
  storage.set(HAPTIC_KEY, Boolean(enabled));
}

export function haptic(pattern = 12) {
  if (getHaptic()) vibrate(pattern);
}

export function clearProfile() {
  storage.remove(NAME_KEY);
}
