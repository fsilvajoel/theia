import Image from "next/image";
import type { ReactNode } from "react";

/** Moldura das telas antes do app: personagem, título e conteúdo. */
export function TelaEntrada({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}): ReactNode {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-8 px-5 py-8">
      <header className="flex flex-col items-center gap-3 text-center">
        <Image
          src="/tehia.svg"
          alt=""
          width={128}
          height={128}
          priority
          className="size-28"
        />
        <h1 className="text-3xl text-balance">{title}</h1>
      </header>
      {children}
    </main>
  );
}
