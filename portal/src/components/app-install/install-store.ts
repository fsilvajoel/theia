/** Evento do Chromium; não está nos tipos do DOM. */
export interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>;
}

// O evento pode chegar antes de o convite ser montado: fica guardado aqui.
let pending: InstallPromptEvent | null = null;
const listeners = new Set<() => void>();

export function setInstallPrompt(event: InstallPromptEvent | null): void {
  pending = event;
  listeners.forEach((listener) => listener());
}

export function getInstallPrompt(): InstallPromptEvent | null {
  return pending;
}

export function subscribeInstallPrompt(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
