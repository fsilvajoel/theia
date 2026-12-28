import { ApiError } from "./erros";

/** Sem resposta neste prazo, a chamada é abandonada e não trava o polling. */
const TIMEOUT_MS = 15_000;

interface RequestOptions {
  method?: "POST" | "PATCH" | "DELETE";
  body?: unknown;
}

/**
 * Chama `/api{path}` na mesma origem. Respostas sem corpo (202, 204) devolvem
 * `undefined`; use `api<void>`. Qualquer falha vira `ApiError`.
 */
export async function api<T>(path: string, init: RequestOptions = {}): Promise<T> {
  let response: Response;
  let text: string;
  try {
    response = await fetch(`/api${path}`, {
      method: init.method ?? "GET",
      // A API recusa escrita que não seja JSON, mesmo sem corpo.
      headers: init.method ? { "Content-Type": "application/json" } : {},
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
      credentials: "same-origin",
      cache: "no-store",
      // Vale também para a leitura do corpo.
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    text = await response.text();
  } catch {
    throw new ApiError(0, "sem_conexao");
  }

  const data = parseJson(text);
  if (!response.ok) {
    throw toApiError(response.status, data);
  }
  if (text === "") {
    return undefined as T;
  }
  if (data === undefined) {
    throw new ApiError(response.status, "erro_inesperado");
  }
  return data as T;
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return undefined;
  }
}

function toApiError(status: number, data: unknown): ApiError {
  const body: { code?: unknown; suggestion?: unknown } =
    typeof data === "object" && data !== null ? data : {};
  return new ApiError(
    status,
    typeof body.code === "string" ? body.code : "erro_inesperado",
    typeof body.suggestion === "string" ? body.suggestion : undefined,
  );
}
