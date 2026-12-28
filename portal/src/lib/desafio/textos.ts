import type { Duration, Topic } from "../api/tipos";

interface TopicTexts {
  name: string;
  did: string;
  mark: string;
}

const TOPICS: Readonly<Record<Topic, TopicTexts>> = {
  estudos: { name: "Estudos", did: "estudou", mark: "Estudei hoje" },
  leitura: { name: "Leitura", did: "leu", mark: "Li hoje" },
  idiomas: {
    name: "Idiomas",
    did: "praticou um idioma",
    mark: "Pratiquei hoje",
  },
  projeto: { name: "Projeto", did: "avançou no projeto", mark: "Avancei hoje" },
  criacao: { name: "Criação", did: "criou algo", mark: "Criei hoje" },
};

const DAY_MS = 86_400_000;

/** Separadores em vez de "da Ana": não se adivinha o gênero de ninguém. */
export function challengeName(
  topic: Topic,
  owner: string,
  duration: Duration,
): string {
  return `${TOPICS[topic].name} · ${owner} · ${duration} dias`;
}

/** `day` e `today` são datas `AAAA-MM-DD`. */
export function feedText(
  topic: Topic,
  nickname: string,
  day: string,
  today: string,
): string {
  return `${nickname} ${TOPICS[topic].did} ${when(day, today)}`;
}

export function markLabel(topic: Topic): string {
  return TOPICS[topic].mark;
}

function when(day: string, today: string): string {
  // Data sem hora é lida como meia-noite UTC: a diferença não depende de fuso.
  const daysAgo = (Date.parse(today) - Date.parse(day)) / DAY_MS;
  if (daysAgo === 0) return "hoje";
  if (daysAgo === 1) return "ontem";
  const [, month, dayOfMonth] = day.split("-");
  return `em ${dayOfMonth}/${month}`;
}
