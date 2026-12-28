import Image from "next/image";
import type { ReactNode } from "react";

/** Vazio é convite: diz o que fazer, com a ação logo abaixo. */
export function EmptyState({
  image = false,
  children,
}: {
  /** Mostra a personagem. */
  image?: boolean;
  children: ReactNode;
}): ReactNode {
  return (
    <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed border-muted-foreground/50 p-6 text-center">
      {image && (
        <Image
          src="/tehia-acolhendo.svg"
          alt=""
          width={96}
          height={96}
          className="size-24"
        />
      )}
      {children}
    </div>
  );
}
