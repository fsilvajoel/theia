import type { Metadata } from "next";
import { Suspense } from "react";

import { TelaDesafio } from "@/components/desafio/tela-desafio";

export const metadata: Metadata = { title: "Desafio · Tehia" };

export default function DesafioPage() {
  return (
    <Suspense>
      <TelaDesafio />
    </Suspense>
  );
}
