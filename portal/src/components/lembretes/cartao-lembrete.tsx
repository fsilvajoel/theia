"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { Lembrete, RespostaLembrete } from "@/lib/lembretes/tipos";

export function CartaoLembrete({
  lembrete,
  horario,
  onResponder,
}: {
  lembrete: Lembrete;
  horario: string;
  onResponder: (id: string, resposta: RespostaLembrete) => void;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{lembrete.titulo}</CardTitle>
        <CardDescription>{horario}</CardDescription>
      </CardHeader>
      <CardContent>
        {lembrete.situacao === "pendente" ? (
          <div className="flex flex-col gap-2 sm:flex-row">
            <Button
              type="button"
              className="min-h-11 flex-1"
              onClick={() => onResponder(lembrete.id, "fiz")}
            >
              1 · Fiz
            </Button>
            <Button
              type="button"
              variant="outline"
              className="min-h-11 flex-1"
              onClick={() => onResponder(lembrete.id, "adiar")}
            >
              2 · Adiar 15 min
            </Button>
            <Button
              type="button"
              variant="outline"
              className="min-h-11 flex-1"
              onClick={() => onResponder(lembrete.id, "hoje_nao")}
            >
              3 · Hoje não
            </Button>
          </div>
        ) : (
          <Badge variant={lembrete.situacao === "feito" ? "default" : "secondary"}>
            {lembrete.situacao === "feito"
              ? "Feito ✓"
              : "Hoje não, sem problema"}
          </Badge>
        )}
      </CardContent>
    </Card>
  );
}
