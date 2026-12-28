"use client";

import { House, Lock, UserRound, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, type ReactNode } from "react";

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
  { href: "/", label: "Início", icon: House },
  { href: "/espaco", label: "Meu espaço", icon: Lock },
  { href: "/conta", label: "Conta", icon: UserRound },
];

function isCurrent(href: string, pathname: string | null): boolean {
  if (pathname === null) {
    return false;
  }
  // As telas de desafio nascem no Início.
  return href === "/"
    ? pathname === "/" || pathname.startsWith("/desafios")
    : pathname === href;
}

function Bar({ pathname }: { pathname: string | null }): ReactNode {
  return (
    <nav
      aria-label="Principal"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-card pb-[env(safe-area-inset-bottom)]"
    >
      <ul className="mx-auto grid max-w-md grid-cols-3">
        {ITEMS.map(({ href, label, icon: Icon }) => {
          const current = isCurrent(href, pathname);
          return (
            <li key={href}>
              <Link
                href={href}
                aria-current={current ? "page" : undefined}
                className="group flex h-16 flex-col items-center justify-center gap-0.5 text-xs font-medium text-muted-foreground outline-none focus-visible:ring-3 focus-visible:ring-ring focus-visible:ring-inset aria-[current=page]:font-bold aria-[current=page]:text-secondary-foreground"
              >
                <span className="flex h-7 w-14 items-center justify-center rounded-full group-aria-[current=page]:bg-secondary">
                  <Icon className="size-5" aria-hidden />
                </span>
                {label}
              </Link>
            </li>
          );
        })}
      </ul>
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
