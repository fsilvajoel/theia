import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = { title: "Administração · Tehia" };

/** A tela é de cliente e não pode exportar o título. */
export default function AdminLayout({ children }: { children: ReactNode }) {
  return children;
}
