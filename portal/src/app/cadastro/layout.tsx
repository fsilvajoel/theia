import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Cadastro · Tehia" };

/** A tela é de cliente e não pode exportar o título. */
export default function CadastroLayout({ children }: { children: ReactNode }) {
  return children;
}
