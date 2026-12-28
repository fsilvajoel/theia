import { ApiError } from "../api/erros";

/** Desenhar leva mais que uma leitura comum. */
const TIMEOUT_MS = 30_000;

/** Busca a imagem com a sessão. Qualquer falha vira `ApiError`. */
export async function fetchCardImage(path: string): Promise<Blob> {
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
  if (body.type !== "image/png") {
    throw new ApiError(response.status, "erro_inesperado");
  }
  return body;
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
