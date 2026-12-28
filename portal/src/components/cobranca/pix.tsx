"use client";

import { useState, type ReactNode } from "react";

import { TOUCH } from "@/components/desafio/comum";
import { Button } from "@/components/ui/button";
import type { Charge } from "@/lib/api/tipos";
import { expiryText, qrSource } from "@/lib/cobranca/cobranca";

/** QR, copia e cola e validade da cobrança aberta. */
export function Pix({ charge }: { charge: Charge }): ReactNode {
  // Guarda o que foi copiado: um código novo volta sem aviso.
  const [result, setResult] = useState<{ code: string; ok: boolean } | null>(
    null,
  );
  const { copy_paste: code, qr_png_base64: qr, expires_at: until } = charge;
  const copied = result !== null && result.code === code ? result.ok : null;

  async function copy(text: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      setResult({ code: text, ok: true });
    } catch {
      setResult({ code: text, ok: false });
    }
  }

  return (
    <div className="flex flex-col gap-2">
      {qr !== null ? (
        // eslint-disable-next-line @next/next/no-img-element -- data URL: não há o que otimizar.
        <img
          src={qrSource(qr)}
          alt="QR code do Pix"
          width={240}
          height={240}
          className="h-auto w-60 max-w-full self-center rounded-xl bg-white p-2"
        />
      ) : null}
      {code !== null ? (
        <>
          <p
            // Rola por dentro: precisa de foco para o teclado alcançar o resto.
            tabIndex={0}
            role="group"
            aria-label="Código Pix copia e cola"
            className="max-h-24 overflow-y-auto rounded-xl bg-muted p-3 font-mono text-xs break-all select-all outline-none focus-visible:ring-3 focus-visible:ring-ring"
          >
            {code}
          </p>
          <Button className={TOUCH} onClick={() => void copy(code)}>
            Copiar código Pix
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
                ? "Código copiado."
                : "Não deu para copiar. Selecione o código."}
          </p>
        </>
      ) : null}
      {until !== null ? (
        <p className="text-sm text-muted-foreground">
          Vale até{" "}
          <span className="whitespace-nowrap">{expiryText(until)}</span>.
        </p>
      ) : null}
    </div>
  );
}
