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
  if (me === null) {
    return loginPath(currentPath);
  }
  if (!me.registered && currentPath !== "/cadastro") {
    return `/cadastro?next=${encodeURIComponent(safeNext(currentPath))}`;
  }
  return null;
}
