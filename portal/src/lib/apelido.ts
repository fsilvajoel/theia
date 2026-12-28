import { ApiError } from "./api/erros";

/** Mensagem para os erros de apelido; `null` se o erro for outro. */
export function nicknameError(error: unknown): string | null {
  if (!(error instanceof ApiError)) {
    return null;
  }
  if (error.code === "apelido_invalido") {
    return "Use de 3 a 20 letras sem acento, números ou _ (não só números).";
  }
  if (error.code === "apelido_ocupado") {
    return error.suggestion
      ? `Esse apelido já tem dono. Que tal ${error.suggestion}?`
      : "Esse apelido já tem dono. Tente outro.";
  }
  return null;
}
