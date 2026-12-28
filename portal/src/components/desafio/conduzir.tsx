"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

import { PANEL, TEXT_LINK, TOUCH, useAction } from "./comum";

/** Botão que só age depois de confirmar. */
export function Confirmacao({
  label,
  ariaLabel,
  title,
  description,
  confirm,
  onConfirm,
}: {
  label: string;
  ariaLabel?: string;
  title: string;
  description: string;
  confirm: string;
  onConfirm: () => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const { busy, run, feedback } = useAction();

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger
        aria-label={ariaLabel}
        render={<Button variant="link" className={TEXT_LINK} />}
      >
        {label}
      </DialogTrigger>
      <DialogContent>
        <DialogTitle>{title}</DialogTitle>
        <DialogDescription>{description}</DialogDescription>
        {feedback}
        <div className="flex flex-wrap justify-end gap-2">
          <DialogClose render={<Button variant="outline" className={TOUCH} />}>
            Voltar
          </DialogClose>
          <Button
            className={TOUCH}
            disabled={busy}
            onClick={() =>
              void run(async () => {
                await onConfirm();
                setOpen(false);
              })
            }
          >
            {confirm}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

export function Conduzir({
  members,
  canRotate,
  onRotate,
  onRemove,
}: {
  members: string[];
  canRotate: boolean;
  onRotate: () => Promise<void>;
  onRemove: (nickname: string) => Promise<void>;
}) {
  if (!canRotate && members.length === 0) return null;

  return (
    <section aria-labelledby="conduzir" className={PANEL}>
      <h2 id="conduzir" className="text-lg">
        Conduzir o desafio
      </h2>
      {canRotate ? (
        <Confirmacao
          label="Trocar o link do convite"
          title="Trocar o link?"
          description="O link antigo deixa de valer. Quem já entrou continua no grupo."
          confirm="Trocar link"
          onConfirm={onRotate}
        />
      ) : null}
      <ul>
        {members.map((nickname) => (
          <li
            key={nickname}
            className="flex items-center justify-between gap-3 border-t border-border"
          >
            <span className="min-w-0 truncate">{nickname}</span>
            <Confirmacao
              label="Remover"
              ariaLabel={`Remover ${nickname}`}
              title={`Remover ${nickname}?`}
              description="Pontos, marcações e palmas dessa pessoa saem do grupo, e o link do convite é trocado."
              confirm="Remover"
              onConfirm={() => onRemove(nickname)}
            />
          </li>
        ))}
      </ul>
    </section>
  );
}
