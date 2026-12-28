import Image from "next/image";
import type { ReactNode } from "react";

import type { Celebration } from "@/lib/api/tipos";

/** Comemoração no próprio lugar. Com movimento reduzido, aparece parada. */
export function Festa({
  kind,
  activeDays,
}: {
  kind: Celebration;
  activeDays: number;
}): ReactNode {
  if (kind === "none") {
    return null;
  }
  const milestone = kind === "milestone";
  return (
    <div
      role="status"
      className={`flex items-center justify-center gap-3 rounded-2xl border-2 px-4 text-center motion-safe:animate-in motion-safe:fade-in-0 motion-safe:zoom-in-75 motion-safe:duration-500 ${
        milestone
          ? "flex-col border-chart-3 bg-card py-5"
          : "border-transparent bg-secondary py-3 text-secondary-foreground"
      }`}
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
        </>
      ) : (
        <p className="font-heading text-lg">
          <span aria-hidden>🎉 </span>Boa! Mais uma feita.
        </p>
      )}
    </div>
  );
}
