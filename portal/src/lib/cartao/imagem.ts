import { ApiError } from "../api/erros";

/** Desenhar leva mais que uma leitura comum. */
const TIMEOUT_MS = 30_000;

export interface CardImage {
  blob: Blob;
  /** O que a imagem mostra, vindo na mesma resposta. */
  text: string;
}

/** Busca a imagem e o texto com a sessão. Qualquer falha vira `ApiError`. */
export async function fetchCardImage(path: string): Promise<CardImage> {
  let response: Response;
  let body: Blob;
  try {
    response = await fetch(`/api${path}`, {
      credentials: "same-origin",
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    body = await response.blob();
  } catch {
    throw new ApiError(0, "sem_conexao");
  }
  if (!response.ok) {
    throw new ApiError(response.status, await errorCode(body));
  }
  const text = cardText(response.headers.get("X-Card-Text"));
  if (body.type !== "image/png" || text === null) {
    throw new ApiError(response.status, "erro_inesperado");
  }
  return { blob: body, text };
}

function cardText(header: string | null): string | null {
  if (!header) return null;
  try {
    return decodeURIComponent(header);
  } catch {
    return null;
  }
}

async function errorCode(body: Blob): Promise<string> {
  try {
    const data: unknown = JSON.parse(await body.text());
    if (typeof data === "object" && data !== null && "code" in data) {
      if (typeof data.code === "string") return data.code;
    }
  } catch {
    // Resposta sem JSON.
  }
  return "erro_inesperado";
}
