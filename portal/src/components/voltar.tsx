"use client";

import { useRouter } from "next/navigation";
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";

/** Volta à tela anterior sem perder o que estava preenchido nela. */
export function Voltar(): ReactNode {
  const router = useRouter();
  return (
    <Button
      variant="secondary"
      className="self-start"
      onClick={() =>
        window.history.length > 1 ? router.back() : router.push("/")
      }
    >
      Voltar
    </Button>
  );
}
