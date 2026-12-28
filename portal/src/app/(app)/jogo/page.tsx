import type { Metadata } from "next";

import { MeuJogo } from "@/components/jogo/meu-jogo";
import { PAGE_WIDE, PageHeader } from "@/components/ui/layout";

export const metadata: Metadata = { title: "Meu jogo · Tehia" };

export default function Jogo() {
  return (
    <main className={PAGE_WIDE}>
      <PageHeader title="Meu jogo" />
      <MeuJogo />
    </main>
  );
}
