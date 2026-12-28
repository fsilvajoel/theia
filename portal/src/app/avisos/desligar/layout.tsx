import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Aviso de sessão · Tehia" };

/** A tela é de cliente e não pode exportar o título. */
export default function AvisoLayout({ children }: { children: ReactNode }) {
  return children;
}
