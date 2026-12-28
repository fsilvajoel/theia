import type { ReactNode } from "react";

const BLOCK = "rounded-2xl bg-foreground/10 motion-safe:animate-pulse";

/** Só o desenho do que vai chegar, sem nada para o leitor de tela. */
export function Bones({
  rows = 2,
  height = "h-16",
}: {
  rows?: number;
  height?: string;
}): ReactNode {
  return (
    <div aria-hidden className="flex w-full flex-col gap-3">
      {Array.from({ length: rows }, (_, index) => (
        <div key={index} className={`${BLOCK} ${height}`} />
      ))}
    </div>
  );
}

export function Skeleton(props: {
  rows?: number;
  height?: string;
}): ReactNode {
  return (
    <div role="status" className="w-full">
      <span className="sr-only">Carregando…</span>
      <Bones {...props} />
    </div>
  );
}
