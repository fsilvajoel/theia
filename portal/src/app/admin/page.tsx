"use client";

import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";

import { useScreen } from "@/components/navegacao";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PAGE_WIDE, PageHeader } from "@/components/ui/layout";
import {
  adminMessage,
  labelFor,
  needsCode,
  parseInteger,
  parseModels,
  parsePace,
  type AdminPanel,
  type AdminParameter,
} from "@/lib/admin/panel";
import { api } from "@/lib/api/cliente";
import { redirectIfExpired } from "@/lib/sessao";

const CARD = "flex flex-col gap-3 rounded-2xl bg-card p-4 ring-1 ring-border";

type State =
  | { step: "loading" }
  | { step: "code" }
  | { step: "panel"; panel: AdminPanel }
  | { step: "failed"; message: string };

/** Quem não é administrador nem chega aqui: `proxy.ts` responde 404. */
export default function Admin(): ReactNode {
  const screen = useScreen();
  const [state, setState] = useState<State>({ step: "loading" });

  const load = useCallback(async (): Promise<void> => {
    const here = screen();
    try {
      const panel = await api<AdminPanel>("/admin/painel");
      if (here()) setState({ step: "panel", panel });
    } catch (error) {
      if (!here() || redirectIfExpired(error)) return;
      setState(
        needsCode(error)
          ? { step: "code" }
          : { step: "failed", message: adminMessage(error) },
      );
    }
  }, [screen]);

  useEffect(() => {
    // Adiado um passo: o efeito não grava estado de forma síncrona.
    const timer = setTimeout(() => void load(), 0);
    return () => {
      clearTimeout(timer);
      // A tela fica guardada pelo Next: nada da área continua em memória.
      setState({ step: "loading" });
    };
  }, [load]);

  return (
    <main className={PAGE_WIDE}>
      <PageHeader title="Administração" />
      {state.step === "loading" && <p role="status">Carregando…</p>}
      {state.step === "failed" && (
        <>
          <p role="alert" className="text-destructive">
            {state.message}
          </p>
          <Button onClick={() => void load()}>Tentar de novo</Button>
        </>
      )}
      {state.step === "code" && <CodeForm onDone={load} />}
      {state.step === "panel" && (
        <Panel
          panel={state.panel}
          reload={load}
          expired={() => setState({ step: "code" })}
        />
      )}
    </main>
  );
}

function CodeForm({ onDone }: { onDone: () => Promise<void> }): ReactNode {
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);

  async function send(event: FormEvent): Promise<void> {
    event.preventDefault();
    setSending(true);
    setError("");
    try {
      await api<void>("/admin/mfa", { method: "POST", body: { codigo: code } });
      setCode("");
      await onDone();
    } catch (failure) {
      if (redirectIfExpired(failure)) return;
      setError(adminMessage(failure));
    }
    setSending(false);
  }

  return (
    <form onSubmit={(event) => void send(event)} className={CARD}>
      <label htmlFor="code" className="font-medium">
        Código do autenticador
      </label>
      <Input
        id="code"
        value={code}
        onChange={(event) => setCode(event.target.value)}
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={7}
      />
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <Button type="submit" size="lg" disabled={sending || code.trim() === ""}>
        Confirmar
      </Button>
    </form>
  );
}

interface Actions {
  reload: () => Promise<void>;
  expired: () => void;
}

function Panel({ panel, reload, expired }: Actions & { panel: AdminPanel }): ReactNode {
  const actions: Actions = { reload, expired };

  async function leave(): Promise<void> {
    try {
      await api<void>("/admin/sair", { method: "POST" });
    } finally {
      expired();
    }
  }

  return (
    <>
      <p className="text-sm text-muted-foreground">
        Mudanças valem em até 45 segundos, sem deploy.
      </p>
      <ModelsForm key={panel.cadeia.modelos.join()} chain={panel.cadeia} {...actions} />
      <PaceForm key={`${panel.ritmo.min_ms}-${panel.ritmo.max_ms}`} pace={panel.ritmo} {...actions} />
      {panel.parametros.map((parameter) => (
        <NumberForm
          key={`${parameter.chave}-${parameter.valor}`}
          parameter={parameter}
          {...actions}
        />
      ))}
      <ModelStates states={panel.modelos} />
      <History entries={panel.historico} />
      <Button variant="secondary" size="lg" onClick={() => void leave()}>
        Encerrar o acesso administrativo
      </Button>
    </>
  );
}

/** Envio comum dos formulários: salva, mostra o que houve e recarrega. */
function useSave({ reload, expired }: Actions): {
  sending: boolean;
  message: string;
  run: (work: () => Promise<string>) => Promise<void>;
  refuse: (code: string) => void;
} {
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState("");

  async function run(work: () => Promise<string>): Promise<void> {
    setSending(true);
    setMessage("");
    try {
      const warning = await work();
      // Com aviso, a tela não recarrega, para ele não sumir.
      if (warning) setMessage(warning);
      else await reload();
    } catch (failure) {
      if (redirectIfExpired(failure)) return;
      if (needsCode(failure)) expired();
      else setMessage(adminMessage(failure));
    }
    setSending(false);
  }

  return { sending, message, run, refuse: setMessage };
}

function Section({
  id,
  origin,
  children,
  onSubmit,
  onReset,
  sending,
  message,
}: {
  id: string;
  origin: string;
  children: ReactNode;
  onSubmit: () => void;
  onReset: () => void;
  sending: boolean;
  message: string;
}): ReactNode {
  const { title, help } = labelFor(id);
  return (
    <form
      aria-label={title}
      noValidate
      className={CARD}
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="text-sm text-muted-foreground">
        {help} {origin === "banco" ? "Definido aqui." : "Usando o padrão."}
      </p>
      {children}
      <p role="status" className="text-sm text-destructive">
        {message}
      </p>
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={sending}>
          Salvar
        </Button>
        {origin === "banco" && (
          <Button type="button" variant="ghost" disabled={sending} onClick={onReset}>
            Voltar ao padrão
          </Button>
        )}
      </div>
    </form>
  );
}

async function restore(key: string): Promise<string> {
  await api<void>(`/admin/valor/${key}`, { method: "DELETE" });
  return "";
}

function ModelsForm({ chain, ...actions }: Actions & { chain: AdminPanel["cadeia"] }): ReactNode {
  const [typed, setTyped] = useState(chain.modelos.join("\n"));
  const save = useSave(actions);
  const key = "ia.cadeia_modelos";

  return (
    <Section
      id={key}
      origin={chain.origem}
      sending={save.sending}
      message={save.message}
      onReset={() => void save.run(() => restore(key))}
      onSubmit={() =>
        void save.run(async () => {
          const { avisos } = await api<{ avisos: string[] }>("/admin/cadeia", {
            method: "POST",
            body: { modelos: parseModels(typed) },
          });
          return avisos.length ? `Salvo. ${avisos.join(" ")}` : "";
        })
      }
    >
      <textarea
        aria-label="Modelos"
        value={typed}
        onChange={(event) => setTyped(event.target.value)}
        rows={chain.maximo}
        spellCheck={false}
        autoCapitalize="none"
        className="w-full rounded-xl border border-muted-foreground/70 bg-card p-3 font-mono text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring"
      />
    </Section>
  );
}

function PaceForm({ pace, ...actions }: Actions & { pace: AdminPanel["ritmo"] }): ReactNode {
  const [min, setMin] = useState(String(pace.min_ms / 1000));
  const [max, setMax] = useState(String(pace.max_ms / 1000));
  const save = useSave(actions);
  const key = "whatsapp.ritmo_resposta";

  return (
    <Section
      id={key}
      origin={pace.origem}
      sending={save.sending}
      message={save.message}
      onReset={() => void save.run(() => restore(key))}
      onSubmit={() => {
        const body = parsePace(min, max, pace.limite_ms);
        if (!body) {
          save.refuse(`Use de 0 a ${pace.limite_ms / 1000} segundos, mínimo até o máximo.`);
          return;
        }
        void save.run(async () => {
          await api<void>("/admin/ritmo", { method: "POST", body });
          return "";
        });
      }}
    >
      <div className="grid grid-cols-2 gap-2">
        <label className="flex flex-col gap-1 text-sm">
          Mínimo (segundos)
          <Input value={min} inputMode="decimal" onChange={(e) => setMin(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          Máximo (segundos)
          <Input value={max} inputMode="decimal" onChange={(e) => setMax(e.target.value)} />
        </label>
      </div>
      <p className="text-sm text-muted-foreground">
        Zerar ou baixar muito aumenta o risco de bloqueio do número.
      </p>
    </Section>
  );
}

function NumberForm({ parameter, ...actions }: Actions & { parameter: AdminParameter }): ReactNode {
  const [typed, setTyped] = useState(parameter.valor === null ? "" : String(parameter.valor));
  const save = useSave(actions);
  const { chave, minimo, maximo } = parameter;

  return (
    <Section
      id={chave}
      origin={parameter.origem}
      sending={save.sending}
      message={save.message}
      onReset={() => void save.run(() => restore(chave))}
      onSubmit={() => {
        const value = parseInteger(typed);
        if (value === null || value < minimo || value > maximo) {
          save.refuse(`Use um número de ${minimo} a ${maximo}.`);
          return;
        }
        void save.run(async () => {
          await api<void>("/admin/parametro", { method: "POST", body: { chave, valor: value } });
          return "";
        });
      }}
    >
      <Input
        aria-label={labelFor(chave).title}
        value={typed}
        inputMode="numeric"
        placeholder="sem valor"
        onChange={(event) => setTyped(event.target.value)}
      />
    </Section>
  );
}

function when(instant: string): string {
  return new Date(instant).toLocaleString("pt-BR");
}

function ModelStates({ states }: { states: AdminPanel["modelos"] }): ReactNode {
  return (
    <section aria-labelledby="states" className={CARD}>
      <h2 id="states" className="text-lg font-semibold">
        Estado dos modelos
      </h2>
      {states.length === 0 && <p className="text-sm">Nenhuma chamada registrada.</p>}
      <ul className="flex flex-col gap-2 text-sm">
        {states.map((state) => (
          <li key={state.modelo} className="wrap-anywhere">
            <span className="font-mono">{state.modelo}</span>
            <br />
            {state.ultimo_sucesso_em
              ? `Último sucesso: ${when(state.ultimo_sucesso_em)}. `
              : "Sem sucesso registrado. "}
            {state.ultimo_erro_em &&
              `Último erro: ${state.ultimo_erro_codigo} em ${when(state.ultimo_erro_em)}.`}
          </li>
        ))}
      </ul>
    </section>
  );
}

function History({ entries }: { entries: AdminPanel["historico"] }): ReactNode {
  return (
    <section aria-labelledby="history" className={CARD}>
      <h2 id="history" className="text-lg font-semibold">
        Últimas alterações
      </h2>
      {entries.length === 0 && <p className="text-sm">Nada alterado ainda.</p>}
      <ul className="flex flex-col gap-2 text-sm">
        {entries.map((entry, index) => (
          <li key={`${entry.em}-${index}`} className="wrap-anywhere">
            {when(entry.em)}, {entry.autor}: {labelFor(entry.chave).title}
            <br />
            <span className="text-muted-foreground">
              {entry.valor_anterior ?? "padrão"} → {entry.valor_novo ?? "padrão"}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
