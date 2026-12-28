"use client";

import { useState, type ReactNode } from "react";

import { Button, buttonVariants } from "@/components/ui/button";
import type { LinkCode } from "@/lib/api/tipos";
import { validUntil } from "@/lib/whatsapp";

/** A mensagem com o código, com atalho para o WhatsApp e para copiar. */
export function CodeMessage({ code }: { code: LinkCode }): ReactNode {
  const [copied, setCopied] = useState<boolean | null>(null);

  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(code.message);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <p className="rounded-xl bg-muted p-3 text-center font-mono text-xl font-bold wrap-anywhere select-all">
        {code.message}
      </p>
      {code.whatsapp_url && (
        <a
          href={code.whatsapp_url}
          target="_blank"
          rel="noreferrer"
          className={buttonVariants({ size: "lg" })}
        >
          Abrir o WhatsApp
        </a>
      )}
      <Button variant="outline" onClick={() => void copy()}>
        Copiar mensagem
      </Button>
      <p
        role="status"
        className={
          copied === null ? "sr-only" : "text-sm text-muted-foreground"
        }
      >
        {copied === null
          ? ""
          : copied
            ? "Mensagem copiada."
            : "Não deu para copiar. Selecione o texto."}
      </p>
      <p className="text-sm text-muted-foreground">
        {validUntil(code.expires_at)}
      </p>
    </div>
  );
}
