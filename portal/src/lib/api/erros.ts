/**
 * Erro de uma chamada à API. `code` é o código estável devolvido pelo servidor,
 * ou `sem_conexao` (sem rede, `status` 0) e `erro_inesperado` (resposta sem código).
 */
export class ApiError extends Error {
  status: number;
  code: string;
  suggestion?: string;

  constructor(status: number, code: string, suggestion?: string) {
    super(code);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.suggestion = suggestion;
  }
}
