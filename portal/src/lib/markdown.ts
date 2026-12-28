/** Só o Markdown que o termo usa: títulos, citação, listas, tabelas e blocos. */
export type Block =
  | { kind: "heading"; level: 1 | 2 | 3; text: string }
  | { kind: "paragraph" | "quote" | "code"; text: string }
  | { kind: "list"; items: string[] }
  | { kind: "table"; head: string[]; rows: string[][] }
  | { kind: "rule" };

const cells = (line: string): string[] =>
  line
    .replace(/^\||\|$/g, "")
    .split("|")
    .map((cell) => cell.trim());

export function parseMarkdown(source: string): Block[] {
  const lines = source.split("\n");
  const blocks: Block[] = [];
  let index = 0;

  /** Consome as linhas seguidas que atendem ao teste. */
  const take = (matches: (line: string) => boolean): string[] => {
    const taken: string[] = [];
    while (index < lines.length && matches(lines[index])) {
      taken.push(lines[index]);
      index += 1;
    }
    return taken;
  };
  const special = /^(#{1,3} |> |- |\||```|---$)/;

  while (index < lines.length) {
    const line = lines[index];
    const heading = /^(#{1,3}) (.+)$/.exec(line);
    if (line.trim() === "") {
      index += 1;
    } else if (heading) {
      const level = heading[1].length as 1 | 2 | 3;
      blocks.push({ kind: "heading", level, text: heading[2] });
      index += 1;
    } else if (line === "---") {
      blocks.push({ kind: "rule" });
      index += 1;
    } else if (line.startsWith("```")) {
      index += 1;
      const code = take((next) => !next.startsWith("```"));
      blocks.push({ kind: "code", text: code.join("\n") });
      index += 1;
    } else if (line.startsWith("> ")) {
      const quote = take((next) => next.startsWith("> "));
      blocks.push({
        kind: "quote",
        text: quote.map((item) => item.slice(2)).join(" "),
      });
    } else if (line.startsWith("- ")) {
      const items = take((next) => next.startsWith("- "));
      blocks.push({ kind: "list", items: items.map((item) => item.slice(2)) });
    } else if (line.startsWith("|")) {
      const [head, , ...rows] = take((next) => next.startsWith("|")).map(cells);
      blocks.push({ kind: "table", head, rows });
    } else {
      const text = take((next) => next.trim() !== "" && !special.test(next));
      blocks.push({ kind: "paragraph", text: text.join(" ") });
    }
  }
  return blocks;
}

/** Trechos em negrito (`**assim**`) ficam nas posições ímpares. */
export function splitBold(text: string): string[] {
  return text.split("**");
}
