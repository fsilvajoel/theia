import type { Metadata } from "next";

import { ListaTarefas } from "@/components/lista-tarefas";
import { PAGE, PageHeader } from "@/components/ui/layout";

export const metadata: Metadata = { title: "Meu espaço · Tehia" };

export default function Espaco() {
  return (
    <main className={PAGE}>
      <PageHeader
        title="Meu espaço"
        aside={
          <p className="rounded-full bg-secondary px-3 py-1 text-sm font-medium text-secondary-foreground">
            <span aria-hidden>🔒 </span>Só você vê
          </p>
        }
      />
      <ListaTarefas />
    </main>
  );
}
