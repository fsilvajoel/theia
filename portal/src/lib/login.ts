import { api } from "./api/cliente";
import { ApiError } from "./api/erros";
import type { LoginModes } from "./api/tipos";

/**
 * Como se entra nesta instalação, perguntado à API em tempo de execução (a
 * imagem do portal é a mesma). API sem a rota: só o link por e-mail.
 */
export async function loadLoginModes(): Promise<LoginModes> {
  try {
    return await api<LoginModes>("/entrar/modo");
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      return { email_link: true, password: false };
    }
    throw error;
  }
}

export function passwordErrorMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : "";
  if (code === "credenciais_invalidas" || code === "requisicao_invalida") {
    return "E-mail ou senha não conferem.";
  }
  if (code === "muitas_tentativas") {
    return "Muitas tentativas. Espere um pouco e tente de novo.";
  }
  return "Não deu para entrar agora. Tente de novo.";
}

export function linkErrorMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : "";
  if (code === "email_invalido" || code === "requisicao_invalida") {
    return "Confira o e-mail.";
  }
  if (code === "email_indisponivel") {
    return "A entrada por link não está disponível agora.";
  }
  if (code === "muitas_tentativas") {
    return "Muitos pedidos seguidos. Espere um pouco e tente de novo.";
  }
  return "Não deu para enviar. Tente de novo.";
}

/** `invalid`: o link já não serve; `retry`: o mesmo link ainda pode funcionar. */
export function confirmFailure(
  error: unknown,
): { state: "invalid" } | { state: "retry"; message: string } {
  const code = error instanceof ApiError ? error.code : "";
  // Token que a API nem aceita ler também não vai funcionar depois.
  if (code === "link_invalido" || code === "requisicao_invalida") {
    return { state: "invalid" };
  }
  return {
    state: "retry",
    message:
      code === "muitas_tentativas"
        ? "Muitas tentativas. Espere um pouco e toque de novo: o link continua valendo por alguns minutos."
        : "Não deu para entrar agora. Tente de novo.",
  };
}
