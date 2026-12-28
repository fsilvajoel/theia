/**
 * Destinos aceitos depois de entrar. Espelha `safe_next_path` da API: uma tela
 * nova que precise de volta após o login entra nas duas listas.
 */
const ALLOWED_PATHS: readonly RegExp[] = [
  /^\/$/,
  /^\/espaco$/,
  /^\/jogo$/,
  /^\/conta$/,
  /^\/ajuda$/,
  /^\/desafios\/novo$/,
  /^\/desafios\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i,
  /^\/desafios\/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\/sala$/i,
  /^\/convite\/[A-Za-z0-9_-]{22,64}$/,
];

/** O próprio caminho, se for uma tela conhecida; senão, o Início. */
export function safeNext(path: string | null): string {
  return path !== null && ALLOWED_PATHS.some((allowed) => allowed.test(path))
    ? path
    : "/";
}

export function loginPath(currentPath: string): string {
  return `/entrar?next=${encodeURIComponent(safeNext(currentPath))}`;
}

/** Lê `#token=...&next=...` do link enviado por e-mail. */
export function parseLoginFragment(
  hash: string,
): { token: string; next: string } | null {
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  const token = params.get("token");
  return token ? { token, next: safeNext(params.get("next")) } : null;
}
