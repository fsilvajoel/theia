import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Entrar · Tehia" };

/** A tela é de cliente e não pode exportar o título. */
export default function EntrarLayout({ children }: { children: ReactNode }) {
  return children;
}
