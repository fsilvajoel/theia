import { Suspense } from "react";

import { TelaDesafio } from "@/components/desafio/tela-desafio";

export default function DesafioPage() {
  return (
    <Suspense>
      <TelaDesafio />
    </Suspense>
  );
}
