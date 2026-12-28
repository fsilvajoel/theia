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
