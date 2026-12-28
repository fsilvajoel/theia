import type { ReactNode } from "react";

import { Navegacao } from "@/components/navegacao";
import { PortaoSessao } from "@/components/portao-sessao";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <>
      {/* Só reserva o espaço da barra; cada página define o próprio <main>. */}
      <div className="flex flex-1 flex-col pb-[calc(4rem+env(safe-area-inset-bottom))]">
        <PortaoSessao>{children}</PortaoSessao>
      </div>
      <Navegacao />
    </>
  );
}
