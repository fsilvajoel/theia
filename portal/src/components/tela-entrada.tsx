import Image from "next/image";
import type { ReactNode } from "react";

import { Wordmark } from "@/components/ui/wordmark";

/** Moldura das telas antes do app: personagem, título e conteúdo. */
export function TelaEntrada({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}): ReactNode {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-5 pt-[calc(1.5rem+env(safe-area-inset-top))] pb-8">
      <header className="flex flex-col items-center gap-3 text-center">
        <Wordmark className="h-8" />
        <Image
          src="/tehia.svg"
          alt=""
          width={128}
          height={128}
          priority
          className="size-28"
        />
        <h1 className="text-[1.75rem] leading-tight">{title}</h1>
      </header>
      {children}
    </main>
  );
}
