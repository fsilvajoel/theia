import { ChevronLeft } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

/** Coluna das telas: estreita no celular; `wide` abre duas colunas. */
export const PAGE =
  "mx-auto flex w-full max-w-md flex-col gap-5 px-4 pt-[calc(1.25rem+env(safe-area-inset-top))] pb-8";
export const PAGE_WIDE = `${PAGE} lg:max-w-4xl`;
export const COLUMNS =
  "flex flex-col gap-5 lg:grid lg:grid-cols-2 lg:items-start lg:gap-8";
export const COLUMN = "flex min-w-0 flex-col gap-5";

export function PageHeader({
  title,
  back,
  aside,
  children,
}: {
  title: string;
  /** Tela de onde esta nasce. */
  back?: { href: string; label: string };
  /** Selo ao lado do título. */
  aside?: ReactNode;
  children?: ReactNode;
}): ReactNode {
  return (
    <header className="flex flex-col gap-2">
      {back && (
        <Link
          href={back.href}
          className="-ml-1.5 inline-flex min-h-11 items-center gap-0.5 self-start rounded-lg pr-2 font-medium text-primary outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring"
        >
          <ChevronLeft aria-hidden className="size-5" />
          {back.label}
        </Link>
      )}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="min-w-0 text-[1.75rem] leading-tight wrap-anywhere">
          {title}
        </h1>
        {aside}
      </div>
      {children}
    </header>
  );
}
