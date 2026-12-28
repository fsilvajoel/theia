import Image from "next/image";
import type { ReactNode } from "react";

import type { Celebration } from "@/lib/api/tipos";

/** Comemoração no próprio lugar. Com movimento reduzido, aparece parada. */
export function Festa({
  kind,
  activeDays,
  gain,
}: {
  kind: Celebration;
  activeDays: number;
  /** O que foi somado ao grupo; só na marcação de um desafio. */
  gain?: string;
}): ReactNode {
  const milestone = kind === "milestone";
  // A região fica sempre montada para o leitor de tela anunciar a troca.
  return (
    <div
      role="status"
      className={
        kind === "none"
          ? "sr-only"
          : `rounded-2xl border-2 px-4 text-center ${
              milestone
                ? "border-chart-3 bg-card py-5"
                : "border-transparent bg-secondary py-3 text-secondary-foreground"
            }`
      }
    >
      {kind !== "none" && (
        <div
          key={`${kind}-${activeDays}`}
          className="flex flex-col items-center gap-3 motion-safe:animate-in motion-safe:fade-in-0 motion-safe:zoom-in-75 motion-safe:duration-500"
        >
          {milestone ? (
            <>
              <Image
                src="/tehia-comemorando.svg"
                alt=""
                width={112}
                height={112}
                className="size-28"
              />
              <p className="font-heading text-xl">
                Você chegou a {activeDays} dias ativos!
              </p>
              {gain && <p>{gain}</p>}
            </>
          ) : (
            <p className="font-heading text-lg">
              <span aria-hidden>🎉 </span>Boa! {gain ?? "Mais uma feita."}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
