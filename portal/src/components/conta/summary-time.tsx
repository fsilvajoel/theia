"use client";

import { useState, type FormEvent, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api/cliente";
import { redirectIfExpired } from "@/lib/sessao";

export const SUMMARY_HINT = "Chega pelo WhatsApp, só em dia em que você fez alguma coisa.";

/** Horário do resumo, com o próprio botão de salvar. */
export function SummaryTime({
  time,
  onSaved,
}: {
  time: string;
  onSaved: (time: string) => void;
}): ReactNode {
  const screen = useScreen();
  const [value, setValue] = useState(time);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<"saved" | "failed" | null>(null);

  async function save(event: FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (saving) return;
    const here = screen();
    setSaving(true);
    setMessage(null);
    try {
      await api<void>("/resumo", { method: "POST", body: { time: value } });
      if (!here()) return;
      setMessage("saved");
      onSaved(value);
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setMessage("failed");
    }
    setSaving(false);
  }

  return (
    <form onSubmit={(event) => void save(event)} className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          Horário
          <Input
            type="time"
            min="12:00"
            max="23:55"
            required
            value={value}
            onChange={(event) => {
              setValue(event.target.value);
              setMessage(null);
            }}
            className="w-auto"
          />
        </label>
        <Button type="submit" variant="outline" aria-busy={saving}>
          Salvar
        </Button>
      </div>
      {message === "saved" && (
        <p role="status" className="text-sm text-muted-foreground">
          Horário salvo.
        </p>
      )}
      {message === "failed" && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para salvar. Tente de novo.
        </p>
      )}
    </form>
  );
}
