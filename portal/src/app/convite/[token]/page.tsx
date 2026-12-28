import type { Metadata } from "next";
import Image from "next/image";
import { Suspense } from "react";

import { PreviaConvite } from "@/components/desafio/previa-convite";
import { Skeleton } from "@/components/ui/skeleton";
import { Wordmark } from "@/components/ui/wordmark";

// O token vai no caminho: ele não pode sair como referência para outro site.
export const metadata: Metadata = {
  title: "Convite · Tehia",
  referrer: "no-referrer",
};

export default function ConvitePage() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col gap-4 px-4 pt-[calc(1.5rem+env(safe-area-inset-top))] pb-8">
      <Wordmark className="h-8 self-center" />
      <Image
        src="/tehia.svg"
        alt=""
        width={96}
        height={96}
        priority
        className="size-24 self-center"
      />
      <Suspense fallback={<Skeleton rows={2} height="h-20" />}>
        <PreviaConvite />
      </Suspense>
    </main>
  );
}
