/**
 * State sementara alur pindai (foto, hasil, pesan gagal).
 * Sengaja tidak disimpan ke localStorage agar foto asli tidak menumpuk.
 */
const state = {
  file: null,
  previewUrl: null,
  lastResult: null,
  failure: null,
};

export function setScanFile(file) {
  clearScanFile();
  state.file = file;
  state.previewUrl = URL.createObjectURL(file);
}

export function clearScanFile() {
  if (state.previewUrl) URL.revokeObjectURL(state.previewUrl);
  state.file = null;
  state.previewUrl = null;
}

export function setLastResult(record) {
  state.lastResult = record;
}

export function setFailure(failure) {
  state.failure = failure;
}

export { state as scanState };
