"use client";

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
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import { ApiError } from "@/lib/api/erros";
import type { Me } from "@/lib/api/tipos";
import { nicknameError } from "@/lib/apelido";
import { loginPath, safeNext } from "@/lib/navegacao";

export default function Cadastro(): ReactNode {
  return (
    <TelaEntrada title="Como chamamos você?">
      <Suspense fallback={<p className="text-center">Carregando…</p>}>
        <SignupForm />
      </Suspense>
    </TelaEntrada>
  );
}

function SignupForm(): ReactNode {
  const next = safeNext(useSearchParams().get("next"));
  const screen = useScreen();
  const [nickname, setNickname] = useState("");
  const [adult, setAdult] = useState(false);
  const [terms, setTerms] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => () => setSending(false), []);

  useEffect(() => {
    const here = screen();
    api<Me>("/eu")
      .then((me) => {
        if (here() && me.registered) {
          window.location.replace(next);
        }
      })
      .catch((failure: unknown) => {
        if (here() && failure instanceof ApiError && failure.status === 401) {
          window.location.replace(loginPath(next));
        }
      });
  }, [next, screen]);

  async function submit(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (!adult || !terms) {
      setError("Marque as duas caixas para continuar.");
      return;
    }
    const here = screen();
    setSending(true);
    setError(null);
    try {
      await api<void>("/cadastro", {
        method: "POST",
        body: { adult, terms, nickname },
      });
      if (here()) {
        window.location.replace(next);
      }
    } catch (failure) {
      if (!here()) {
        return;
      }
      // Volta para o destino (convite, por exemplo), não para o cadastro.
      if (failure instanceof ApiError && failure.status === 401) {
        window.location.replace(loginPath(next));
        return;
      }
      setError(nicknameError(failure) ?? "Não deu para salvar. Tente de novo.");
      setSending(false);
    }
  }

  return (
    <form onSubmit={(event) => void submit(event)} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <label htmlFor="nickname" className="font-medium">
          Apelido
        </label>
        <p id="nickname-hint" className="text-sm text-muted-foreground">
          É assim que os grupos vão ver você
        </p>
        <Input
          id="nickname"
          required
          maxLength={20}
          autoCapitalize="none"
          autoComplete="off"
          aria-describedby="nickname-hint"
          value={nickname}
          onChange={(event) => setNickname(event.target.value)}
        />
      </div>
      <label className="flex min-h-11 items-center gap-3">
        <Checkbox checked={adult} onCheckedChange={setAdult} />
        Tenho 18 anos ou mais
      </label>
      <div className="flex flex-col gap-2">
        <label className="flex min-h-11 items-center gap-3">
          <Checkbox checked={terms} onCheckedChange={setTerms} />
          Li e aceito o termo
        </label>
        <Terms />
      </div>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <Button type="submit" size="lg" disabled={sending}>
        Começar
      </Button>
    </form>
  );
}

function Terms(): ReactNode {
  return (
    <details className="rounded-lg bg-card p-3 text-sm ring-1 ring-foreground/10">
      <summary className="flex min-h-11 cursor-pointer items-center font-medium text-primary">
        Ver o resumo do termo
      </summary>
      <ul className="mt-2 flex list-disc flex-col gap-1 pl-5">
        <li>Seu e-mail serve só para você entrar.</li>
        <li>Grupos veem seu apelido e o que você marca no desafio.</li>
        <li>
          Grupos nunca veem suas tarefas: nem texto, nem assunto, horário ou
          quantidade.
        </li>
        <li>É um teste grátis, só para maiores de 18 anos.</li>
        <li>Em Conta, “Apagar tudo” apaga sua conta.</li>
      </ul>
    </details>
  );
}
