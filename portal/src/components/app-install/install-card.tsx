"use client";

import { useState, useSyncExternalStore, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { installOffer, isIos } from "@/lib/install";

import {
  getInstallPrompt,
  setInstallPrompt,
  subscribeInstallPrompt,
} from "./install-store";

const DISMISSED_KEY = "tehia:install-dismissed";

/** Navegação privada pode recusar o armazenamento. */
function wasDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISSED_KEY) !== null;
  } catch {
    return false;
  }
}

function currentOffer(): ReturnType<typeof installOffer> {
  return installOffer({
    standalone: window.matchMedia("(display-mode: standalone)").matches,
    dismissed: wasDismissed(),
    canPrompt: getInstallPrompt() !== null,
    ios: isIos(navigator.userAgent, navigator.maxTouchPoints),
  });
}

/** Convite discreto, dispensável de vez. */
export function InstallCard(): ReactNode {
  const offer = useSyncExternalStore(
    subscribeInstallPrompt,
    currentOffer,
    () => null,
  );
  const [closed, setClosed] = useState(false);

  if (offer === null || closed) return null;

  function dismiss(): void {
    try {
      localStorage.setItem(DISMISSED_KEY, "1");
    } catch {
      // Some só nesta visita.
    }
    setClosed(true);
  }

  async function install(): Promise<void> {
    const prompt = getInstallPrompt();
    // O pedido só pode ser usado uma vez.
    setInstallPrompt(null);
    await prompt?.prompt();
  }

  return (
    <section
      aria-labelledby="instalar"
      className="flex flex-col gap-2 rounded-2xl bg-secondary p-4 text-secondary-foreground"
    >
      <h2 id="instalar" className="text-lg">
        Tehia na tela do celular
      </h2>
      <p>
        {offer === "ios"
          ? "Toque em Compartilhar e depois em Adicionar à Tela de Início."
          : "Abra direto, sem procurar no navegador."}
      </p>
      <div className="flex flex-wrap gap-2">
        {offer === "prompt" && (
          <Button onClick={() => void install()}>Instalar</Button>
        )}
        <Button variant="ghost" onClick={dismiss}>
          Agora não
        </Button>
      </div>
    </section>
  );
}
