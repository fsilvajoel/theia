import type { Metadata } from "next";

import { ListaTarefas } from "@/components/lista-tarefas";

export const metadata: Metadata = { title: "Meu espaço · Tehia" };

export default function Espaco() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-col gap-5 px-4 py-6">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-3xl">Meu espaço</h1>
        <p className="rounded-full bg-secondary px-3 py-1 text-sm font-medium text-secondary-foreground">
          🔒 Só você vê
        </p>
      </header>
      <ListaTarefas />
    </main>
  );
}
