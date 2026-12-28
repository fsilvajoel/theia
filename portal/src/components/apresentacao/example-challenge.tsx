import type { ReactNode } from "react";

import { KnotThread } from "@/components/apresentacao/knot-thread";
import { challengeName, feedText } from "@/lib/desafio/textos";

const TODAY = "2027-01-07";

/** Desafio inventado, rotulado como exemplo; usa as mesmas frases do app. */
export function ExampleChallenge(): ReactNode {
  return (
    <figure className="flex flex-col gap-3 rounded-3xl bg-card p-5 text-card-foreground sm:p-6">
      <figcaption className="flex flex-col gap-1">
        <span className="text-sm text-muted-foreground">Exemplo</span>
        <span className="font-heading text-xl font-extrabold wrap-anywhere">
          {challengeName("leitura", "Ana", 7)}
        </span>
        <span>Dia 4 de 7</span>
      </figcaption>
      <KnotThread day={4} duration={7} />
      <ul className="flex flex-col gap-2">
        {["Ana", "Léo"].map((nickname) => (
          <li
            key={nickname}
            className="rounded-xl bg-secondary px-4 py-3 text-secondary-foreground"
          >
            {feedText("leitura", nickname, TODAY, TODAY)}
          </li>
        ))}
      </ul>
    </figure>
  );
}
