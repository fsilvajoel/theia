import Image from "next/image";

import { PainelLembretes } from "@/components/lembretes/painel-lembretes";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col px-6 py-10">
      <header className="flex flex-col items-center gap-4 text-center">
        <Image
          src="/tehia.svg"
          alt="Personagem Tehia"
          width={200}
          height={200}
          priority
          className="h-32 w-32"
        />
        <h1 className="font-heading text-3xl text-foreground">
          Oi! Eu sou a Tehia.
        </h1>
        <p className="text-base text-muted-foreground">
          Lembra junto. Sem culpa.
        </p>
      </header>
      <div className="mt-10">
        <PainelLembretes />
      </div>
    </main>
  );
}
