import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

export function ConfirmDialog({
  open,
  onOpenChange,
  trigger,
  title,
  description,
  action,
  destructive = false,
  sending,
  error,
  onConfirm,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  trigger: string;
  title: string;
  description: string;
  action: string;
  destructive?: boolean;
  sending: boolean;
  error: string | null;
  onConfirm: () => void;
}): ReactNode {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogTrigger
        render={
          <Button variant={destructive ? "destructive" : "default"} size="lg" />
        }
      >
        {trigger}
      </DialogTrigger>
      <DialogContent>
        <DialogTitle>{title}</DialogTitle>
        <DialogDescription>{description}</DialogDescription>
        {error && (
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>
        )}
        <Button
          size="lg"
          variant={destructive ? "destructive" : "default"}
          disabled={sending}
          focusableWhenDisabled
          onClick={onConfirm}
        >
          {action}
        </Button>
        <DialogClose disabled={sending} render={<Button variant="ghost" />}>
          Voltar
        </DialogClose>
      </DialogContent>
    </Dialog>
  );
}
