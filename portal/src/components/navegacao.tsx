"use client";

import { Lock, Sprout, UserRound, UsersRound, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, type ReactNode } from "react";

import { Wordmark } from "@/components/ui/wordmark";

/**
 * Para ignorar respostas que chegam depois de sair da tela. Chame antes do
 * `await`; a função devolvida diz se a pessoa continua na mesma visita.
 */
export function useScreen(): () => () => boolean {
  const visit = useRef(0);
  useEffect(
    () => () => {
      visit.current += 1;
    },
    [],
  );
  return useCallback(() => {
    const current = visit.current;
    return () => visit.current === current;
  }, []);
}

const ITEMS: readonly { href: string; label: string; icon: LucideIcon }[] = [
  { href: "/", label: "Juntos", icon: UsersRound },
  { href: "/jogo", label: "Meu jogo", icon: Sprout },
  { href: "/espaco", label: "Meu espaço", icon: Lock },
  { href: "/conta", label: "Conta", icon: UserRound },
];

function isCurrent(href: string, pathname: string | null): boolean {
  if (pathname === null) {
    return false;
  }
  // As telas de desafio nascem em Juntos.
  return href === "/"
    ? pathname === "/" || pathname.startsWith("/desafios")
    : pathname === href;
}

function Bar({ pathname }: { pathname: string | null }): ReactNode {
  return (
    <nav
      aria-label="Principal"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-card pb-[env(safe-area-inset-bottom)] md:top-0 md:bottom-auto md:border-t-0 md:border-b md:pt-[env(safe-area-inset-top)] md:pb-0"
    >
      <div className="mx-auto flex max-w-4xl items-center justify-between md:px-4">
        <Wordmark className="hidden h-8 md:block" />
        <ul className="grid w-full grid-cols-4 md:flex md:w-auto md:gap-1">
        {ITEMS.map(({ href, label, icon: Icon }) => {
          const current = isCurrent(href, pathname);
          return (
            <li key={href} className="min-w-0">
              <Link
                href={href}
                aria-current={current ? "page" : undefined}
                className="group flex h-16 flex-col items-center justify-center gap-0.5 text-center leading-tight md:flex-row md:gap-1 md:px-2 md:text-sm text-xs font-medium text-muted-foreground outline-none focus-visible:ring-3 focus-visible:ring-ring focus-visible:ring-inset aria-[current=page]:font-bold aria-[current=page]:text-secondary-foreground"
              >
                <span className="flex h-7 w-full max-w-14 items-center justify-center rounded-full transition-colors group-aria-[current=page]:bg-secondary md:w-10">
                  <Icon className="size-5" aria-hidden />
                </span>
                {label}
              </Link>
            </li>
          );
        })}
        </ul>
      </div>
    </nav>
  );
}

function CurrentBar(): ReactNode {
  return <Bar pathname={usePathname()} />;
}

/** Navegação inferior. O limite de Suspense cobre rotas com parâmetro. */
export function Navegacao(): ReactNode {
  return (
    <Suspense fallback={<Bar pathname={null} />}>
      <CurrentBar />
    </Suspense>
  );
}
