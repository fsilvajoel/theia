import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Conta · Tehia" };

/** A tela é de cliente e não pode exportar o título. */
export default function ContaLayout({ children }: { children: ReactNode }) {
  return children;
}
