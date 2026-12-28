/** Como convidar a instalar: pelo pedido do navegador ou ensinando no iPhone. */
export type InstallOffer = "prompt" | "ios";

export function installOffer(state: {
  /** Já aberto como app instalado. */
  standalone: boolean;
  dismissed: boolean;
  /** O navegador entregou o pedido de instalação. */
  canPrompt: boolean;
  ios: boolean;
}): InstallOffer | null {
  if (state.standalone || state.dismissed) return null;
  if (state.canPrompt) return "prompt";
  return state.ios ? "ios" : null;
}

/** O iPad se apresenta como Mac; o toque é o que o diferencia. */
export function isIos(userAgent: string, touchPoints: number): boolean {
  return (
    /iPhone|iPad|iPod/.test(userAgent) ||
    (userAgent.includes("Macintosh") && touchPoints > 1)
  );
}
