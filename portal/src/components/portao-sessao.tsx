"use client";

import Image from "next/image";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api/cliente";
import type { Me } from "@/lib/api/tipos";
import { destinationFor, redirectIfExpired } from "@/lib/sessao";

/** Só mostra as telas para quem tem sessão e cadastro completo. */
export function PortaoSessao({ children }: { children: ReactNode }): ReactNode {
  const [state, setState] = useState<"loading" | "ready" | "offline">("loading");
  const screen = useScreen();

  const check = useCallback(() => {
    const here = screen();
    api<Me>("/eu")
      .then((me) => {
        if (!here()) {
          return;
        }
        const target = destinationFor(me, window.location.pathname);
        if (target) {
          window.location.replace(target);
        } else {
          setState("ready");
        }
      })
      .catch((error: unknown) => {
        if (here() && !redirectIfExpired(error)) {
          setState("offline");
        }
      });
  }, [screen]);

  useEffect(check, [check]);

  if (state === "ready") {
    return children;
  }
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col items-center justify-center gap-4 px-4 py-10 text-center">
      {state === "loading" ? (
        <Skeleton rows={3} height="h-24" />
      ) : (
        <>
          <Image
            src="/tehia-acolhendo.svg"
            alt=""
            width={96}
            height={96}
            className="size-24"
          />
          <p role="alert" className="text-lg">
            Sem conexão agora.
          </p>
          <Button
            onClick={() => {
              setState("loading");
              check();
            }}
          >
            Tentar de novo
          </Button>
        </>
      )}
    </main>
  );
}
