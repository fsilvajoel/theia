"use client";

import { ChevronRight, CircleHelp, Lock, Sprout, type LucideIcon } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { InstallCard } from "@/components/app-install/install-card";
import { SummaryCard } from "@/components/conta/summary-card";
import { PANEL } from "@/components/desafio/comum";
import { DesafiosAtivos } from "@/components/desafio/desafios-ativos";
import { COLUMN, COLUMNS, PAGE_WIDE, PageHeader } from "@/components/ui/layout";

export default function Juntos(): ReactNode {
  return (
    <main className={PAGE_WIDE}>
      <PageHeader title="Juntos" />
      <div className={COLUMNS}>
        <div className={COLUMN}>
          <SummaryCard />
          <DesafiosAtivos />
        </div>
        <div className={COLUMN}>
          <Shortcut href="/jogo" icon={Sprout} title="Meu jogo">
            Seus dias ativos e marcos.
          </Shortcut>
          <Shortcut href="/espaco" icon={Lock} title="Meu espaço">
            Suas tarefas, só você vê.
          </Shortcut>
          <Shortcut href="/ajuda" icon={CircleHelp} title="O que dá para fazer">
            Portal, WhatsApp e Muse, num lugar só.
          </Shortcut>
        </div>
      </div>
      <InstallCard />
    </main>
  );
}

function Shortcut({
  href,
  icon: Icon,
  title,
  children,
}: {
  href: string;
  icon: LucideIcon;
  title: string;
  children: ReactNode;
}): ReactNode {
  return (
    <Link
      href={href}
      className={`${PANEL} flex min-h-14 items-center gap-3 outline-none hover:bg-secondary focus-visible:ring-3 focus-visible:ring-ring`}
    >
      <Icon aria-hidden className="size-5 shrink-0" />
      <span className="min-w-0 flex-1">
        <span className="block font-medium">{title}</span>
        <span className="block text-sm text-muted-foreground">{children}</span>
      </span>
      <ChevronRight aria-hidden className="size-5 shrink-0" />
    </Link>
  );
}
