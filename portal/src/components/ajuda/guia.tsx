"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useState, type ReactNode } from "react";

import { Aviso, PANEL, PRIMARY_LINK, TEXT_LINK } from "@/components/desafio/comum";
import { useConsulta } from "@/components/desafio/use-consulta";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { ProductFeatures } from "@/lib/api/tipos";
import { portalItems, whatsappCommands, whatsappUrl, type Item } from "@/lib/recursos";

/** Tudo o que está ligado, onde fica e como usar nos canais. */
export function Guia(): ReactNode {
  const { data, error, reload } = useConsulta<ProductFeatures>("/recursos");

  if (data === null) {
    return error ? (
      <Aviso error={error} onRetry={() => void reload()} />
    ) : (
      <Skeleton rows={3} height="h-32" />
    );
  }
  const url = whatsappUrl(data.whatsapp_number);
  return (
    <>
      <Section id="portal" title="Aqui no portal">
        <ul className="flex flex-col gap-3">
          {portalItems(data).map((item) => (
            <li key={item.title}>
              <Card item={item} />
            </li>
          ))}
        </ul>
      </Section>

      <Section id="whatsapp" title="No WhatsApp">
        <p>
          {data.whatsapp_linking
            ? "Ligue seu número em Conta para usar a mesma conta nos dois lugares."
            : "O WhatsApp e o portal ainda têm contas separadas."}
        </p>
        {url ? (
          <a href={url} target="_blank" rel="noreferrer" className={PRIMARY_LINK}>
            Abrir a conversa com a Tehia
          </a>
        ) : (
          <p className="text-sm text-muted-foreground">
            Peça o número da Tehia a quem convidou você.
          </p>
        )}
        {data.whatsapp_linking && (
          <Link href="/conta" className={`${TEXT_LINK} self-start`}>
            Ligar meu número
          </Link>
        )}
        <dl className={`${PANEL} flex flex-col gap-2`}>
          {whatsappCommands(data).map((item) => (
            <div key={item.title}>
              <dt className="font-medium">{item.title}</dt>
              <dd className="text-sm text-muted-foreground">{item.text}</dd>
            </div>
          ))}
        </dl>
      </Section>

      {data.muse_url && (
        <Muse
          url={data.muse_url}
          challenges={data.challenges}
          summary={data.evening_summary && data.single_game}
        />
      )}

      {data.admin && (
        <Section id="admin" title="Administração">
          <a href="/admin" className={`${TEXT_LINK} self-start`}>
            Abrir a área administrativa
          </a>
        </Section>
      )}
    </>
  );
}

function Section({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: ReactNode;
}): ReactNode {
  return (
    <section aria-labelledby={`guia-${id}`} className="flex flex-col gap-3">
      <h2 id={`guia-${id}`} className="text-xl">
        {title}
      </h2>
      {children}
    </section>
  );
}

function Card({ item }: { item: Item }): ReactNode {
  return (
    <Link
      href={item.href ?? "/"}
      className={`${PANEL} flex min-h-14 items-center gap-3 outline-none hover:bg-secondary focus-visible:ring-3 focus-visible:ring-ring`}
    >
      <span className="min-w-0 flex-1">
        <span className="block font-medium">{item.title}</span>
        <span className="block text-sm text-muted-foreground">{item.text}</span>
      </span>
      <ChevronRight aria-hidden className="size-5 shrink-0" />
    </Link>
  );
}

function Muse({
  url,
  challenges,
  summary,
}: {
  url: string;
  challenges: boolean;
  summary: boolean;
}): ReactNode {
  const [copied, setCopied] = useState<boolean | null>(null);

  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <Section id="muse" title="No Muse, o assistente da Meta">
      <p>
        Pelo Muse você lista, anota, conclui, remove e remarca tarefas, desfaz a última alteração
        (conclusão não se desfaz) e vê seu progresso
        {challenges ? ", além de ver seus desafios e marcar o dia neles" : ""}.
        {summary ? " Dá para ligar, desligar e mudar o horário do resumo do fim do dia." : ""}
      </p>
      <ol className="ml-5 flex list-decimal flex-col gap-2">
        <li>
          No Muse, crie um conector com este endereço:
          <span className="mt-1 block font-mono text-sm wrap-anywhere">{url}</span>
        </li>
        <li>Mande MUSE para a Tehia no WhatsApp: ela responde um código.</li>
        <li>Digite o código na página que o Muse abrir e aceite.</li>
      </ol>
      <Button variant="secondary" size="lg" onClick={() => void copy()}>
        Copiar endereço
      </Button>
      <p role="status" className="text-sm">
        {copied === null ? "" : copied ? "Endereço copiado." : "Não deu para copiar: selecione o texto."}
      </p>
      <p className="text-sm text-muted-foreground">
        Para desligar, mande MUSE SAIR no WhatsApp.
      </p>
    </Section>
  );
}
