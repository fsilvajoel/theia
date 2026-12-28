import type { ReactNode } from "react";

import { Navegacao } from "@/components/navegacao";
import { PortaoSessao } from "@/components/portao-sessao";

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <>
      {/* Só reserva o espaço da barra; cada página define o próprio <main>. */}
      <div className="flex flex-1 flex-col pb-[calc(4rem+env(safe-area-inset-bottom))] md:pt-[calc(4rem+env(safe-area-inset-top))] md:pb-0">
        <PortaoSessao>{children}</PortaoSessao>
      </div>
      <Navegacao />
    </>
  );
}
