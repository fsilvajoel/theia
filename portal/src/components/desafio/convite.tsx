"use client";

import { useState, useSyncExternalStore } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { PANEL, TOUCH } from "./comum";

function subscribeNothing(): () => void {
  return () => {};
}

export function Convite({ url }: { url: string }) {
  const [copied, setCopied] = useState<boolean | null>(null);
  const canShare = useSyncExternalStore(
    subscribeNothing,
    () => typeof navigator.share === "function",
    () => false,
  );

  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  async function share(): Promise<void> {
    try {
      await navigator.share({ text: "Entra no meu desafio na Tehia?", url });
    } catch {
      // Fechar a folha de compartilhamento não é erro.
    }
  }

  return (
    <section aria-labelledby="chame" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="chame" className="text-lg">
        Chame sua turma
      </h2>
      <Input
        readOnly
        value={url}
        aria-label="Link do convite"
        onFocus={(event) => event.currentTarget.select()}
      />
      <div className="flex flex-wrap gap-2">
        <Button className={`${TOUCH} flex-1`} onClick={() => void copy()}>
          Copiar link
        </Button>
        {canShare ? (
          <Button
            variant="outline"
            className={`${TOUCH} flex-1`}
            onClick={() => void share()}
          >
            Compartilhar
          </Button>
        ) : null}
      </div>
      <p
        role="status"
        className={
          copied === null ? "sr-only" : "text-sm text-muted-foreground"
        }
      >
        {copied === null
          ? ""
          : copied
            ? "Link copiado."
            : "Selecione o link acima e copie."}
      </p>
    </section>
  );
}
