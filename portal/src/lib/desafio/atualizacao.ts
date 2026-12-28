/**
 * Chama `load` já e depois a cada `everyMs`, sem empilhar chamadas. Com a aba
 * escondida não consulta; ao voltar, atualiza na hora. Devolve a função que
 * encerra. Só no navegador; os erros são tratados pelo próprio `load`.
 */
export function startPolling(
  load: () => Promise<void>,
  everyMs: number,
): () => void {
  let pending = false;

  async function run(): Promise<void> {
    if (pending || document.visibilityState === "hidden") return;
    pending = true;
    try {
      await load();
    } catch {
      // A próxima volta tenta de novo.
    } finally {
      pending = false;
    }
  }

  const tick = (): void => void run();
  const timer = setInterval(tick, everyMs);
  document.addEventListener("visibilitychange", tick);
  tick();

  return () => {
    clearInterval(timer);
    document.removeEventListener("visibilitychange", tick);
  };
}
