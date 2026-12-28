import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

import { TERMO } from "./termo";

describe("termo", () => {
  it("é igual ao de docs/legal", () => {
    const source = readFileSync(
      new URL("../../../docs/legal/termo-de-uso.md", import.meta.url),
      "utf-8",
    );
    expect(TERMO).toBe(source);
  });
});
