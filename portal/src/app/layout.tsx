import type { Metadata, Viewport } from "next";
import { Inter, Nunito } from "next/font/google";
import type { ReactNode } from "react";

import { AppShell } from "@/components/app-install/app-shell";
import "./globals.css";

const inter = Inter({
  variable: "--font-sans",
  subsets: ["latin"],
  display: "swap",
});

const nunitoTitulos = Nunito({
  variable: "--font-heading",
  subsets: ["latin"],
  weight: "800",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Tehia",
  description: "Faça junto. Sem culpa.",
  appleWebApp: { capable: true, title: "Tehia" },
};

export const viewport: Viewport = {
  // A barra do aparelho acompanha o fundo da tela.
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F4EDE1" },
    { media: "(prefers-color-scheme: dark)", color: "#0E2220" },
  ],
  viewportFit: "cover",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="pt-BR"
      className={`${inter.variable} ${nunitoTitulos.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <AppShell />
        {children}
      </body>
    </html>
  );
}
