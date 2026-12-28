"use client";

import Link from "next/link";
import {
  useEffect,
  useLayoutEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { useScreen } from "@/components/navegacao";
import { NoticeOption } from "@/components/conta/notice-option";
import { SummaryOption } from "@/components/conta/summary-option";
import { WebNoticeOption } from "@/components/conta/web-notice-option";
import { WhatsappSection } from "@/components/whatsapp";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { PAGE, PageHeader } from "@/components/ui/layout";
import { api } from "@/lib/api/cliente";
import { nicknameError } from "@/lib/apelido";
import type { Me } from "@/lib/api/tipos";
import { redirectIfExpired } from "@/lib/sessao";

const NOT_SAVED = "Não deu para salvar. Tente de novo.";

export default function Conta(): ReactNode {
  return (
    <main className={PAGE}>
      <PageHeader title="Conta" />
      <Nickname />
      <WhatsappSection />
      <WebNoticeOption />
      <NoticeOption />
      <SummaryOption />
      <SignOut />
      <DeleteAll />
      <Link
        href="/ajuda"
        className={buttonVariants({ variant: "link", className: "self-center" })}
      >
        O que dá para fazer
      </Link>
      <Link
        href="/termo"
        className={buttonVariants({ variant: "link", className: "self-center" })}
      >
        Termo de uso e privacidade
      </Link>
    </main>
  );
}

function Nickname(): ReactNode {
  const screen = useScreen();
  const [me, setMe] = useState<Me | null>(null);
  const [nickname, setNickname] = useState("");
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(
    null,
  );

  useEffect(() => {
    const here = screen();
    api<Me>("/eu")
      .then((data) => {
        if (here()) {
          setMe(data);
          setNickname(data.nickname ?? "");
        }
      })
      .catch((error: unknown) => {
        if (here() && !redirectIfExpired(error)) {
          setMessage({ ok: false, text: "Sem conexão agora." });
        }
      });
    return () => {
      setSending(false);
      setMessage(null);
    };
  }, [screen]);

  async function save(event: FormEvent): Promise<void> {
    event.preventDefault();
    const here = screen();
    setSending(true);
    setMessage(null);
    try {
      await api<void>("/eu", { method: "PATCH", body: { nickname } });
      if (here()) {
        setMe((current) => current && { ...current, nickname });
        setMessage({ ok: true, text: "Apelido salvo." });
        setSending(false);
      }
    } catch (error) {
      if (!here() || redirectIfExpired(error)) {
        return;
      }
      setMessage({ ok: false, text: nicknameError(error) ?? NOT_SAVED });
      setSending(false);
    }
  }

  return (
    <form
      onSubmit={(event) => void save(event)}
      className="flex flex-col gap-2 rounded-2xl bg-card p-4 ring-1 ring-border"
    >
      <label htmlFor="nickname" className="font-medium">
        Apelido
      </label>
      <p id="nickname-hint" className="text-sm text-muted-foreground">
        É assim que os grupos vão ver você
        {me ? `. Você entra com ${me.email}.` : "."}
      </p>
      <div className="flex gap-2">
        <Input
          id="nickname"
          value={nickname}
          onChange={(event) => setNickname(event.target.value)}
          aria-describedby="nickname-hint"
          maxLength={20}
          autoCapitalize="none"
          autoComplete="off"
          disabled={me === null}
        />
        <Button
          type="submit"
          className="h-12"
          disabled={sending || me === null || nickname === me.nickname}
        >
          Salvar
        </Button>
      </div>
      <p role="status" className={message?.ok ? "text-sm text-primary" : "sr-only"}>
        {message?.ok ? message.text : ""}
      </p>
      {message && !message.ok && (
        <p role="alert" className="text-sm text-destructive">
          {message.text}
        </p>
      )}
    </form>
  );
}

function SignOut(): ReactNode {
  const screen = useScreen();
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => () => setSending(false), []);

  async function leave(path: "/sair" | "/sair/todos"): Promise<void> {
    const here = screen();
    setSending(true);
    setError(false);
    try {
      await api<void>(path, { method: "POST" });
      // Carga completa: nada da conta fica em memória.
      window.location.replace("/entrar");
    } catch (failure) {
      if (!here() || redirectIfExpired(failure)) {
        return;
      }
      setError(true);
      setSending(false);
    }
  }

  return (
    <section aria-label="Sair" className="flex flex-col gap-2">
      <Button
        variant="secondary"
        size="lg"
        disabled={sending}
        onClick={() => void leave("/sair")}
      >
        Sair
      </Button>
      <Button
        variant="ghost"
        disabled={sending}
        onClick={() => void leave("/sair/todos")}
      >
        Sair de todos os aparelhos
      </Button>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          Não deu para sair agora. Tente de novo.
        </p>
      )}
    </section>
  );
}

function DeleteAll(): ReactNode {
  const screen = useScreen();
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(false);

  function toggle(next: boolean): void {
    // Durante o envio não há o que cancelar: o pedido já saiu.
    if (sending) {
      return;
    }
    setOpen(next);
    setConfirm("");
    setError(false);
    setSending(false);
  }

  // A tela fica guardada pelo Next: a confirmação não pode reaparecer aberta.
  useLayoutEffect(
    () => () => {
      setOpen(false);
      setConfirm("");
    },
    [],
  );

  async function erase(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (confirm !== "APAGAR" || sending) {
      return;
    }
    const here = screen();
    setSending(true);
    setError(false);
    try {
      await api<void>("/eu", { method: "DELETE", body: { confirm: "APAGAR" } });
      window.location.replace("/entrar");
    } catch (failure) {
      if (!here() || redirectIfExpired(failure)) {
        return;
      }
      setError(true);
      setSending(false);
    }
  }

  return (
    <section aria-label="Apagar" className="mt-3 border-t border-border pt-6">
      <Dialog open={open} onOpenChange={toggle}>
        <DialogTrigger
          render={<Button variant="destructive" className="w-full" />}
        >
          Apagar tudo
        </DialogTrigger>
        <DialogContent>
          <DialogTitle>Apagar tudo?</DialogTitle>
          <DialogDescription>
            Sua conta, tarefas, dias ativos e participações em grupos são
            apagados. Não dá para desfazer.
          </DialogDescription>
          <form
            onSubmit={(event) => void erase(event)}
            className="flex flex-col gap-3"
          >
            <label htmlFor="confirm-delete" className="font-medium">
              Para confirmar, digite APAGAR
            </label>
            <Input
              id="confirm-delete"
              value={confirm}
              onChange={(event) => setConfirm(event.target.value)}
              autoCapitalize="characters"
              autoComplete="off"
            />
            {error && (
              <p role="alert" className="text-sm text-destructive">
                Não deu para apagar agora. Tente de novo.
              </p>
            )}
            <Button
              type="submit"
              size="lg"
              className="bg-destructive text-primary-foreground hover:bg-destructive/90"
              disabled={confirm !== "APAGAR" || sending}
            >
              Apagar tudo
            </Button>
            <DialogClose
              disabled={sending}
              render={<Button variant="ghost" />}
            >
              Cancelar
            </DialogClose>
          </form>
        </DialogContent>
      </Dialog>
    </section>
  );
}
