import type { Metadata } from "next";
import Image from "next/image";
import { Suspense } from "react";

import { PreviaConvite } from "@/components/desafio/previa-convite";

// O token vai no caminho: ele não pode sair como referência para outro site.
export const metadata: Metadata = {
  title: "Convite · Tehia",
  referrer: "no-referrer",
};

export default function ConvitePage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-4 px-4 py-8">
      <Image
        src="/tehia.svg"
        alt=""
        width={96}
        height={96}
        priority
        className="size-24 self-center"
      />
      <Suspense fallback={<p className="text-muted-foreground">Carregando…</p>}>
        <PreviaConvite />
      </Suspense>
    </main>
  );
}
