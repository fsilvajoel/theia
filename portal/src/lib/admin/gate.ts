/**
 * Porta das telas `/admin`: quem decide é a API. Qualquer resposta que não seja
 * "esta sessão é de um administrador", inclusive falha de rede, vira 404.
 */
export async function mayOpenAdmin(
  apiOrigin: string,
  cookie: string | null,
  send: typeof fetch = fetch,
): Promise<boolean> {
  if (!cookie) {
    return false;
  }
  try {
    const response = await send(`${apiOrigin}/api/admin/sessao`, {
      headers: { cookie },
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(5_000),
    });
    return response.status === 200;
  } catch {
    return false;
  }
}
