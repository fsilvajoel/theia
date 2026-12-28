"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { TelaEntrada } from "@/components/tela-entrada";
import { Button, buttonVariants } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import { confirmFailure } from "@/lib/login";
import { loginPath, parseLoginFragment } from "@/lib/navegacao";
import { currentSession, destinationFor } from "@/lib/sessao";

type Fragment = ReturnType<typeof parseLoginFragment>;

export default function Confirmar(): ReactNode {
  const screen = useScreen();
  const link = useRef<Fragment>(null);
  const [state, setState] = useState<
    "idle" | "sending" | "signed-in" | "invalid" | "missing" | "retry"
  >("idle");
  const [signedAs, setSignedAs] = useState<string | null>(null);
  const [back, setBack] = useState("/");
  const [retryMessage, setRetryMessage] = useState("");

  // Guarda o token só em memória e o tira da barra de endereço. Nunca confirma.
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    const read = () => {
      const found = parseLoginFragment(window.location.hash);
      if (found) {
        link.current = found;
      }
      // Adiado: o roteador do Next só passa a acompanhar `replaceState` depois
      // dos efeitos dele. Antes disso, ele devolveria o #token à barra.
      timer = setTimeout(() => {
        if (window.location.hash) {
          window.history.replaceState(null, "", window.location.pathname);
        }
        if (found) {
          setState("idle");
        } else if (!link.current) {
          setState("missing");
        }
      }, 0);
    };
    read();
    window.addEventListener("hashchange", read);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("hashchange", read);
    };
  }, []);

  /**
   * Um link repassado trocaria a sessão sem a pessoa perceber. Quem já está
   * dentro decide antes; o link só é gasto em `confirm`.
   */
  async function enter(): Promise<void> {
    const here = screen();
    setState("sending");
    const me = await currentSession();
    if (!here()) {
      return;
    }
    if (me) {
      // "Continuar como estou" leva ao destino do link.
      setBack(link.current?.next ?? "/");
      setSignedAs(me.nickname);
      setState("signed-in");
    } else {
      await confirm();
    }
  }

  async function confirm(): Promise<void> {
    const found = link.current;
    if (!found) {
      setState("missing");
      return;
    }
    const here = screen();
    setBack(found.next);
    setState("sending");
    try {
      await api<void>("/entrar/confirmar", {
        method: "POST",
        body: { token: found.token },
      });
    } catch (error) {
      if (here()) {
        const failure = confirmFailure(error);
        if (failure.state === "retry") setRetryMessage(failure.message);
        setState(failure.state);
      }
      return;
    }
    // O link já foi usado: se /eu não responder, a tela de destino resolve.
    const me = await currentSession();
    if (here()) {
      const signup = me && destinationFor(me, found.next);
      window.location.replace(signup ?? found.next);
    }
  }

  return (
    <TelaEntrada title="Quase lá">
      {state === "invalid" || state === "missing" ? (
        <div className="flex flex-col gap-4 text-center">
          <p role="alert" className="text-lg">
            {state === "missing"
              ? "Abra de novo o link do seu e-mail"
              : "Esse link não vale mais. Peça outro, é rápido."}
          </p>
          <Link
            href={loginPath(back)}
            className={buttonVariants({ size: "lg" })}
          >
            Pedir outro link
          </Link>
        </div>
      ) : state === "signed-in" ? (
        <div className="flex flex-col gap-3 text-center">
          <p role="alert" className="text-lg wrap-anywhere">
            Você já está dentro{signedAs ? ` como ${signedAs}` : ""}. Este link
            pode ser de outra conta.
          </p>
          <Link href={back} replace className={buttonVariants({ size: "lg" })}>
            Continuar como estou
          </Link>
          <Button variant="secondary" size="lg" onClick={() => void confirm()}>
            Trocar de conta
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3 text-center">
          {state === "retry" && (
            <p role="alert" className="text-sm text-destructive">
              {retryMessage}
            </p>
          )}
          <Button
            size="lg"
            disabled={state === "sending"}
            onClick={() => void enter()}
          >
            Entrar na Tehia
          </Button>
        </div>
      )}
    </TelaEntrada>
  );
}
