import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Voltar } from "@/components/voltar";
import { parseMarkdown, splitBold, type Block } from "@/lib/markdown";
import { TERMO } from "@/lib/termo";

export const metadata: Metadata = { title: "Termo de uso · Tehia" };

function inline(text: string): ReactNode {
  return splitBold(text).map((part, index) =>
    index % 2 ? <strong key={index}>{part}</strong> : part,
  );
}

function render(block: Block, key: number): ReactNode {
  switch (block.kind) {
    case "heading": {
      const Tag = `h${block.level}` as const;
      const size = ["text-2xl", "mt-4 text-xl", "mt-2 text-lg"][block.level - 1];
      return (
        <Tag key={key} className={size}>
          {inline(block.text)}
        </Tag>
      );
    }
    case "paragraph":
      return <p key={key}>{inline(block.text)}</p>;
    case "quote":
      return (
        <blockquote key={key} className="rounded-lg bg-secondary p-3">
          {inline(block.text)}
        </blockquote>
      );
    case "code":
      return (
        <pre
          key={key}
          className="rounded-lg bg-card p-3 font-sans text-sm whitespace-pre-wrap"
        >
          {block.text}
        </pre>
      );
    case "list":
      return (
        <ul key={key} className="flex list-disc flex-col gap-1 pl-5">
          {block.items.map((item, index) => (
            <li key={index}>{inline(item)}</li>
          ))}
        </ul>
      );
    case "table":
      // Rola na própria caixa, sem alargar a página no celular.
      return (
        <div
          key={key}
          tabIndex={0}
          role="region"
          aria-label={`Tabela: ${block.head.join(", ")}`}
          className="overflow-x-auto rounded-lg bg-card outline-none focus-visible:ring-3 focus-visible:ring-ring"
        >
          <table className="w-full min-w-md text-left text-sm">
            <thead>
              <tr>
                {block.head.map((cell, index) => (
                  <th key={index} className="p-2 align-top">
                    {inline(cell)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, rowIndex) => (
                <tr key={rowIndex} className="border-t">
                  {row.map((cell, index) => (
                    <td key={index} className="p-2 align-top">
                      {inline(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "rule":
      return <hr key={key} />;
  }
}

export default function Termo() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-3 px-5 pt-[calc(1.5rem+env(safe-area-inset-top))] pb-8 leading-relaxed wrap-anywhere">
      <Voltar />
      {parseMarkdown(TERMO).map(render)}
    </main>
  );
}
