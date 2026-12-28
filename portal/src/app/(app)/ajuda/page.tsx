import type { Metadata } from "next";

import { Guia } from "@/components/ajuda/guia";
import { PAGE, PageHeader } from "@/components/ui/layout";

export const metadata: Metadata = { title: "O que dá para fazer · Tehia" };

export default function Ajuda() {
  return (
    <main className={PAGE}>
      <PageHeader title="O que dá para fazer" back={{ href: "/", label: "Juntos" }} />
      <Guia />
    </main>
  );
}
