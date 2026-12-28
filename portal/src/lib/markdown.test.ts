import { describe, expect, it } from "vitest";

import { parseMarkdown, splitBold } from "./markdown";
import { TERMO } from "./termo";

describe("parseMarkdown", () => {
  it("separa os blocos usados no termo", () => {
    const source = "# T\n\n> aviso\n\n- um\n- dois\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```text\nOi\n```\n---\nfim";
    expect(parseMarkdown(source)).toEqual([
      { kind: "heading", level: 1, text: "T" },
      { kind: "quote", text: "aviso" },
      { kind: "list", items: ["um", "dois"] },
      { kind: "table", head: ["a", "b"], rows: [["1", "2"]] },
      { kind: "code", text: "Oi" },
      { kind: "rule" },
      { kind: "paragraph", text: "fim" },
    ]);
  });

  it("lê o termo inteiro", () => {
    expect(parseMarkdown(TERMO).length).toBeGreaterThan(50);
    expect(splitBold("a **b** c")).toEqual(["a ", "b", " c"]);
  });
});
