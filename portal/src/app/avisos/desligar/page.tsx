"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { TelaEntrada } from "@/components/tela-entrada";
import { Button, buttonVariants } from "@/components/ui/button";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import { parseUnsubscribeToken } from "@/lib/sala/room";

type State = "idle" | "sending" | "done" | "invalid" | "retry";

/** Pública: quem recebeu o e-mail desliga o aviso sem entrar. */
export default function Desligar(): ReactNode {
  const screen = useScreen();
  const token = useRef<string | null>(null);
  const [state, setState] = useState<State>("idle");

  // Guarda o token só em memória e o tira da barra de endereço. Nunca desliga
  // sozinha: leitores de e-mail abrem links antes da pessoa.
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    const read = (): void => {
      const found = parseUnsubscribeToken(window.location.hash);
      if (found) token.current = found;
      // Adiado: o roteador do Next só acompanha `replaceState` depois dos
      // efeitos dele.
      timer = setTimeout(() => {
        if (window.location.hash) {
          window.history.replaceState(null, "", window.location.pathname);
        }
        if (found) {
          setState("idle");
        } else if (!token.current) {
          setState("invalid");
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

  async function turnOff(): Promise<void> {
    if (!token.current || state === "sending") return;
    const here = screen();
    setState("sending");
    try {
      await api<void>("/avisos/desligar", {
        method: "POST",
        body: { token: token.current },
      });
      if (here()) setState("done");
    } catch (error) {
      if (here()) {
        const unknown = error instanceof ApiError && error.status === 404;
        setState(unknown ? "invalid" : "retry");
      }
    }
  }

  return (
    <TelaEntrada title="Aviso de sessão">
      <div className="flex flex-col gap-4 text-center">
        {/* Sempre montado, para o leitor de tela anunciar o resultado. */}
        <p role="status" className="text-lg">
          {state === "done"
            ? "Aviso desligado. Você não vai mais receber esse e-mail."
            : state === "invalid"
              ? "Esse link não é válido. Abra de novo o link do e-mail ou desligue o aviso na Conta."
              : ""}
        </p>
        {state === "done" || state === "invalid" ? (
          <Link href="/" className={buttonVariants({ size: "lg" })}>
            Ir para a Tehia
          </Link>
        ) : (
          <>
            <p>Parar de receber o e-mail de quando alguém começa uma sessão?</p>
            {state === "retry" && (
              <p role="alert" className="text-sm text-destructive">
                Não deu para desligar agora. Tente de novo.
              </p>
            )}
            <Button
              size="lg"
              className="data-disabled:opacity-50"
              disabled={state === "sending"}
              focusableWhenDisabled
              onClick={() => void turnOff()}
            >
              Desligar o aviso
            </Button>
          </>
        )}
      </div>
    </TelaEntrada>
  );
}
