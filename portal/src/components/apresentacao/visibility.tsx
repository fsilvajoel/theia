import type { ReactNode } from "react";

const SEEN: readonly string[] = [
  "Seu apelido e seus dias no desafio.",
  "Que você marcou o dia, com uma frase pronta.",
  "Com 4 ou mais pessoas, o total de dias ativos do grupo, num número só.",
];

const NEVER_SEEN: readonly string[] = [
  "Suas tarefas pessoais: nem texto, nem assunto, horário ou quantidade.",
  "Quem não apareceu. Ninguém é informado disso.",
];

export function Visibility(): ReactNode {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      <List
        id="seen"
        title="O que o grupo vê"
        items={SEEN}
        tone="bg-card text-card-foreground"
      />
      <List
        id="never-seen"
        title="O que o grupo nunca vê"
        items={NEVER_SEEN}
        tone="bg-primary text-primary-foreground"
        note="Suas tarefas pessoais só ajudam o grupo a somar dias ativos."
      />
    </div>
  );
}

function List({
  id,
  title,
  items,
  tone,
  note,
}: {
  id: string;
  title: string;
  items: readonly string[];
  tone: string;
  note?: string;
}): ReactNode {
  return (
    <section
      aria-labelledby={id}
      className={`flex flex-col gap-4 rounded-3xl p-6 ${tone}`}
    >
      <h2 id={id} className="text-2xl">
        {title}
      </h2>
      <ul className="flex list-disc flex-col gap-3 pl-5">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      {note && <p className="font-semibold">{note}</p>}
    </section>
  );
}
