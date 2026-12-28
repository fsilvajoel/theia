import { describe, expect, it } from "vitest";

import { ApiError } from "../api/erros";
import {
  canRetry,
  createProblem,
  errorText,
  NEXT_ROUND_GONE,
} from "./avisos";

describe("avisos", () => {
  it("usa o texto da tela para o status", () => {
    const gone = new ApiError(404, "nao_encontrado");
    expect(errorText(gone, { 404: NEXT_ROUND_GONE })).toBe(NEXT_ROUND_GONE);
    expect(errorText(gone)).toBe("Isso não está mais disponível.");
  });

  it("não oferece repetir o que nunca daria certo", () => {
    expect(canRetry(new ApiError(422, "dados_invalidos"))).toBe(false);
    expect(canRetry(new ApiError(409, "lotado"))).toBe(false);
    expect(canRetry(new ApiError(0, "sem_conexao"))).toBe(true);
  });

  it("explica as recusas de repetir, sem oferecer de novo", () => {
    for (const code of ["nao_encerrado", "ja_repetido"]) {
      const refused = new ApiError(409, code);
      expect(errorText(refused)).not.toBe("Não deu certo agora.");
      expect(canRetry(refused)).toBe(false);
    }
  });

  it("convida a tentar mais tarde enquanto a liberação não sai", () => {
    const waiting = new ApiError(409, "aguardando_liberacao");
    expect(errorText(waiting)).toContain("sendo liberado");
    expect(canRetry(waiting)).toBe(true);
  });

  it("separa data recusada de criação sem resposta", () => {
    expect(createProblem(new ApiError(422, "dados_invalidos"))).toBe(
      "data_invalida",
    );
    expect(createProblem(new ApiError(0, "sem_conexao"))).toBe("talvez_criado");
    expect(createProblem(new ApiError(502, "erro_inesperado"))).toBe(
      "talvez_criado",
    );
    expect(createProblem(new ApiError(429, "muitas_tentativas"))).toBe("outro");
  });
});
