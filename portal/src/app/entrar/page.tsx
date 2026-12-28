"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Suspense,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { useScreen } from "@/components/navegacao";
import { TelaEntrada } from "@/components/tela-entrada";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import { safeNext } from "@/lib/navegacao";

const RESEND_SECONDS = 60;

function errorMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : "";
  if (code === "email_invalido") {
    return "Confira o e-mail.";
  }
  if (code === "muitas_tentativas") {
    return "Muitos pedidos seguidos. Espere um pouco e tente de novo.";
  }
  return "Não deu para enviar. Tente de novo.";
}

export default function Entrar(): ReactNode {
  return (
    <TelaEntrada title="Faça junto. Sem culpa.">
      <Suspense fallback={<p className="text-center">Carregando…</p>}>
        <LoginForm />
      </Suspense>
      <Link
        href="/conheca"
        className="inline-flex min-h-11 items-center self-center rounded-lg px-3 text-sm text-muted-foreground underline underline-offset-4 outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring"
      >
        O que é a Tehia?
      </Link>
    </TelaEntrada>
  );
}

function LoginForm(): ReactNode {
  const next = safeNext(useSearchParams().get("next"));
  const screen = useScreen();
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [wait, setWait] = useState(0);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => setSending(false), []);

  useEffect(() => {
    if (wait === 0) {
      return;
    }
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  async function send(event?: FormEvent): Promise<void> {
    event?.preventDefault();
    const here = screen();
    setSending(true);
    setError(null);
    try {
      await api<void>("/entrar", { method: "POST", body: { email, next } });
      if (here()) {
        setSent(true);
        setWait(RESEND_SECONDS);
        setSending(false);
      }
    } catch (failure) {
      if (here()) {
        setError(errorMessage(failure));
        setSending(false);
      }
    }
  }

  const alert = error && (
    <p role="alert" className="text-sm text-destructive">
      {error}
    </p>
  );

  // A região de status fica sempre montada; só o texto muda.
  const status = (
    <p role="status" className={sent ? "text-center text-lg" : "sr-only"}>
      {sent ? "Olhe seu e-mail. O link vale por 15 minutos." : ""}
    </p>
  );

  if (sent) {
    return (
      <div className="flex flex-col gap-3 text-center">
        {status}
        <p className="text-sm text-muted-foreground wrap-anywhere">{email}</p>
        {alert}
        <Button
          variant="secondary"
          size="lg"
          disabled={sending || wait > 0}
          onClick={() => void send()}
        >
          {wait > 0 ? `Enviar de novo em ${wait} s` : "Enviar de novo"}
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            setSent(false);
            setError(null);
          }}
        >
          Usar outro e-mail
        </Button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {status}
      <form onSubmit={(event) => void send(event)} className="flex flex-col gap-3">
        <label htmlFor="email" className="font-medium">
          Seu e-mail
        </label>
        <Input
          id="email"
          type="email"
          required
          autoComplete="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        {alert}
        <Button type="submit" size="lg" disabled={sending}>
          Receber link
        </Button>
      </form>
    </div>
  );
}
