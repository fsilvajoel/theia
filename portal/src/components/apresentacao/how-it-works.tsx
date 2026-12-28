import type { ReactNode } from "react";

interface Step {
  title: string;
  text: string;
}

const STEPS: readonly Step[] = [
  {
    title: "Escolha o assunto",
    text: "Estudos, leitura, idiomas, projeto pessoal ou criação.",
  },
  {
    title: "Escolha a duração",
    text: "7 ou 21 dias, com a data de início que você quiser.",
  },
  {
    title: "Chame pelo link",
    text: "O grupo tem de 2 a 10 pessoas. Dá para entrar até o 3º dia.",
  },
  {
    title: "Marque o dia",
    text: "Um toque, e o grupo lê uma frase pronta, como “Ana leu hoje”.",
  },
];

/** Os passos pendurados no fio: em pé no celular, deitado na tela larga. */
export function HowItWorks(): ReactNode {
  return (
    <section aria-labelledby="how-it-works" className="flex flex-col gap-6">
      <h2 id="how-it-works" className="text-2xl">
        Como funciona
      </h2>
      <ol className="flex flex-col lg:grid lg:grid-cols-4 lg:gap-6">
        {STEPS.map((step) => (
          <li
            key={step.title}
            className="group relative flex gap-4 pb-7 last:pb-0 lg:flex-col lg:pb-0"
          >
            <span
              aria-hidden
              className="absolute top-5 bottom-0 left-[0.5625rem] w-0.5 bg-border group-last:hidden lg:top-[0.5625rem] lg:bottom-auto lg:left-5 lg:h-0.5 lg:w-[calc(100%+0.25rem)]"
            />
            <span
              aria-hidden
              className="relative mt-0.5 size-5 shrink-0 rounded-full bg-primary ring-4 ring-background group-last:bg-chart-2 lg:mt-0"
            />
            <div className="flex min-w-0 flex-col gap-1">
              <h3 className="text-lg leading-snug">{step.title}</h3>
              <p className="text-muted-foreground">{step.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
