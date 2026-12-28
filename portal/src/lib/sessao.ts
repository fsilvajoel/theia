import { api } from "./api/cliente";
import { ApiError } from "./api/erros";
import type { Me } from "./api/tipos";
import { loginPath, safeNext } from "./navegacao";

/**
 * Para onde redirecionar quem está em `currentPath` (só o caminho, sem busca),
 * ou `null` para ficar. `me` nulo significa sem sessão.
 */
export function destinationFor(
  me: Me | null,
  currentPath: string,
): string | null {
  // As telas de entrada cuidam da própria navegação; redirecionar daria laço.
  if (currentPath === "/entrar" || currentPath === "/entrar/confirmar") {
    return null;
  }
  // Desligar o aviso por e-mail não pede login.
  if (currentPath === "/avisos/desligar") {
    return null;
  }
  if (me === null) {
    return loginPath(currentPath);
  }
  if (!me.registered && currentPath !== "/cadastro") {
    return `/cadastro?next=${encodeURIComponent(safeNext(currentPath))}`;
  }
  return null;
}

/**
 * Só o portão inicial usa: visitante que abre "/" vê a apresentação em vez de
 * Entrar. `null` quando vale a regra comum.
 */
export function visitorLanding(
  me: Me | null,
  currentPath: string,
): string | null {
  return me === null && currentPath === "/" ? "/conheca" : null;
}

/**
 * Sessão vencida (401): leva a Entrar guardando a tela atual e devolve `true`.
 * Use no `catch` de toda chamada autenticada. A carga completa da página descarta
 * o que a navegação do Next guardava em memória.
 */
export function redirectIfExpired(error: unknown): boolean {
  if (!(error instanceof ApiError) || error.status !== 401) {
    return false;
  }
  window.location.replace(loginPath(window.location.pathname));
  return true;
}

/**
 * Quem está com sessão neste aparelho, ou `null`. Falha de rede também dá
 * `null`: serve para avisar, nunca para barrar a pessoa.
 */
export function currentSession(): Promise<Me | null> {
  return api<Me>("/eu").catch(() => null);
}
