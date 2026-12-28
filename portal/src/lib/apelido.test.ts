import { describe, expect, it } from "vitest";

import { nicknameError } from "./apelido";
import { ApiError } from "./api/erros";

describe("nicknameError", () => {
  it("mostra a sugestão quando o apelido está ocupado", () => {
    expect(
      nicknameError(new ApiError(409, "apelido_ocupado", "ana_1")),
    ).toContain("ana_1");
  });

  it("devolve null para outros erros", () => {
    expect(nicknameError(new ApiError(0, "sem_conexao"))).toBeNull();
  });
});
