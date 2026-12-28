import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { ExampleChallenge } from "@/components/apresentacao/example-challenge";
import { HowItWorks } from "@/components/apresentacao/how-it-works";
import { Visibility } from "@/components/apresentacao/visibility";
import { buttonVariants } from "@/components/ui/button";
import { Wordmark } from "@/components/ui/wordmark";

export const metadata: Metadata = {
  title: "Conheça a Tehia",
  description: "Companhia para fazer as coisas, em grupo pequeno.",
};

const TEXT_LINK =
  "inline-flex min-h-11 min-w-11 items-center justify-center rounded-lg px-2 font-semibold text-primary underline-offset-4 outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring";

export default function Conheca(): ReactNode {
  return (
    <div className="mx-auto flex w-full max-w-5xl flex-col gap-14 px-5 pt-[calc(1rem+env(safe-area-inset-top))] pb-8 lg:gap-20 lg:px-8">
      <header className="flex items-center justify-between gap-4">
        <Wordmark className="h-7" />
        <Link href="/entrar" className={TEXT_LINK}>
          Entrar
        </Link>
      </header>

      <main className="flex flex-col gap-14 lg:gap-20">
        <div className="flex flex-col gap-10 lg:grid lg:grid-cols-[1.2fr_1fr] lg:items-center lg:gap-14">
          <div className="flex flex-col items-start gap-5">
            <h1 className="text-[2.25rem] leading-[1.1] sm:text-5xl lg:text-6xl">
              Companhia para fazer as coisas, em grupo pequeno
            </h1>
            <p className="max-w-md text-lg text-muted-foreground">
              Chame quem você conhece para estudar, ler ou tirar um projeto do
              lugar. Cada pessoa marca o seu dia, e o grupo vê quando você
              aparece.
            </p>
            <Link
              href="/entrar"
              className={buttonVariants({
                size: "lg",
                className: "w-full sm:w-56",
              })}
            >
              Começar
            </Link>
            <p className="text-sm text-muted-foreground">
              Para pessoas com 18 anos ou mais.
            </p>
          </div>
          <ExampleChallenge />
        </div>

        <HowItWorks />
        <Visibility />
      </main>

      <footer className="flex flex-col items-center gap-2 border-t pt-6 text-center">
        <Link
          href="/entrar"
          className={buttonVariants({
            size: "lg",
            className: "w-full sm:w-56",
          })}
        >
          Começar
        </Link>
        <Link href="/termo" className={TEXT_LINK}>
          Termo de uso
        </Link>
      </footer>
    </div>
  );
}
