import type { Metadata } from "next";
import { NovoDesafio } from "@/components/desafio/novo-desafio";

export const metadata: Metadata = { title: "Novo desafio · Tehia" };

export default function NovoDesafioPage() {
  return <NovoDesafio />;
}
