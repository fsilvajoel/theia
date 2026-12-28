"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useScreen } from "@/components/navegacao";
import { api } from "@/lib/api/cliente";
import type { ApiError } from "@/lib/api/erros";
import type { Duration, Topic } from "@/lib/api/tipos";
import { addDays } from "@/lib/desafio/datas";
import { redirectIfExpired } from "@/lib/sessao";

import { Aviso, PAGE, TEXT_LINK, useToday } from "./comum";
import { asApiError } from "./use-consulta";

const TOPIC_OPTIONS: readonly { value: Topic; label: string }[] = [
  { value: "estudos", label: "Estudos" },
  { value: "leitura", label: "Leitura" },
  { value: "idiomas", label: "Idiomas" },
  { value: "projeto", label: "Projeto pessoal" },
  { value: "criacao", label: "Criação" },
];

const DURATIONS: readonly Duration[] = [7, 21];

const CHOICE =
  "flex min-h-12 cursor-pointer items-center justify-center rounded-xl bg-card px-3 text-center font-medium ring-1 ring-border has-checked:bg-primary has-checked:text-primary-foreground has-checked:ring-primary has-focus-visible:ring-3 has-focus-visible:ring-ring";

export function NovoDesafio() {
  const router = useRouter();
  const screen = useScreen();
  const today = useToday();
  const [topic, setTopic] = useState<Topic>("estudos");
  const [duration, setDuration] = useState<Duration>(7);
  const [chosenStart, setStartsOn] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const startsOn = chosenStart || today;

  async function create(): Promise<void> {
    const here = screen();
    setBusy(true);
    setError(null);
    try {
      const { id } = await api<{ id: string }>("/desafios", {
        method: "POST",
        body: { topic, duration, starts_on: startsOn },
      });
      // A tela do desafio mostra o convite ou o código de liberação.
      if (here()) router.push(`/desafios/${id}`);
    } catch (caught) {
      if (!redirectIfExpired(caught) && here()) setError(asApiError(caught));
    } finally {
      setBusy(false);
    }
  }

  function submit(event: FormEvent): void {
    event.preventDefault();
    void create();
  }

  return (
    <main className={PAGE}>
      <Link href="/" className={`${TEXT_LINK} self-start`}>
        ← Início
      </Link>
      <h1 className="text-2xl">Novo desafio</h1>
      <form onSubmit={submit} className="flex flex-col gap-6">
        <fieldset>
          <legend className="mb-2 font-medium">Assunto</legend>
          <div className="grid grid-cols-2 gap-2">
            {TOPIC_OPTIONS.map((option) => (
              <label key={option.value} className={CHOICE}>
                <input
                  type="radio"
                  name="assunto"
                  className="sr-only"
                  checked={topic === option.value}
                  onChange={() => setTopic(option.value)}
                />
                {option.label}
              </label>
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend className="mb-2 font-medium">Duração</legend>
          <div className="grid grid-cols-2 gap-2">
            {DURATIONS.map((days) => (
              <label key={days} className={CHOICE}>
                <input
                  type="radio"
                  name="duracao"
                  className="sr-only"
                  checked={duration === days}
                  onChange={() => setDuration(days)}
                />
                {days} dias
              </label>
            ))}
          </div>
        </fieldset>
        <div className="flex flex-col gap-2">
          <label htmlFor="inicio" className="font-medium">
            Início
          </label>
          <Input
            id="inicio"
            type="date"
            required
            min={today || undefined}
            max={today ? addDays(today, 30) : undefined}
            value={startsOn}
            onChange={(event) => setStartsOn(event.target.value)}
          />
        </div>
        {error ? <Aviso error={error} onRetry={() => void create()} /> : null}
        <Button
          type="submit"
          className="min-h-12 text-base"
          disabled={busy || !today}
        >
          Criar desafio
        </Button>
      </form>
    </main>
  );
}
