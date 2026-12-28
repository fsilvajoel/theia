/** O que o aparelho precisa oferecer para compartilhar um arquivo. */
export interface ShareDevice {
  share?: (data: ShareData) => Promise<void>;
  canShare?: (data: ShareData) => boolean;
}

export function canShareFile(device: ShareDevice, file: File): boolean {
  return (
    typeof device.share === "function" &&
    typeof device.canShare === "function" &&
    device.canShare({ files: [file] })
  );
}

/** Fechar a folha de compartilhamento não é erro. */
export function isShareCancel(error: unknown): boolean {
  return (
    typeof error === "object" &&
    error !== null &&
    "name" in error &&
    error.name === "AbortError"
  );
}
