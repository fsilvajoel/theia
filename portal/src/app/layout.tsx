import type { Metadata, Viewport } from "next";
import { Inter, Nunito } from "next/font/google";
import type { ReactNode } from "react";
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
  description: "Sua secretária no WhatsApp. Lembra junto, sem culpa.",
};

export const viewport: Viewport = {
  themeColor: "#1E6F6A",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="pt-BR"
      className={`${inter.variable} ${nunitoTitulos.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
