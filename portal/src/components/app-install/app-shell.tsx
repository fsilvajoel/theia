"use client";

import { useEffect, useSyncExternalStore, type ReactNode } from "react";

import { setInstallPrompt, type InstallPromptEvent } from "./install-store";

function subscribeConnection(listener: () => void): () => void {
  window.addEventListener("online", listener);
  window.addEventListener("offline", listener);
  return () => {
    window.removeEventListener("online", listener);
    window.removeEventListener("offline", listener);
  };
}

/** Registra o app instalável e avisa quando a internet cai. */
export function AppShell(): ReactNode {
  const online = useSyncExternalStore(
    subscribeConnection,
    () => navigator.onLine,
    () => true,
  );

  useEffect(() => {
    if (
      process.env.NODE_ENV === "production" &&
      "serviceWorker" in navigator
    ) {
      // Sem ele o site funciona igual, só não há tela de sem internet.
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
    const keep = (event: Event): void => {
      event.preventDefault();
      setInstallPrompt(event as InstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", keep);
    return () => window.removeEventListener("beforeinstallprompt", keep);
  }, []);

  // A região fica montada para o leitor de tela anunciar a queda.
  return (
    <div
      role="status"
      className={
        online
          ? "sr-only"
          : "sticky top-0 z-50 bg-foreground px-4 pt-[calc(0.5rem+env(safe-area-inset-top))] pb-2 text-center text-sm font-medium text-background md:top-16"
      }
    >
      {online ? "" : "Sem internet. O que mudar agora não é salvo."}
    </div>
  );
}
