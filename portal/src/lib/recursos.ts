/** O que a tela "O que dá para fazer" lista, conforme o que está ligado. */

import type { ProductFeatures } from "./api/tipos";

export interface Item {
  title: string;
  text: string;
  /** Tela do portal onde se faz. */
  href?: string;
}

export function portalItems(features: ProductFeatures): Item[] {
  const items: Item[] = [
    {
      title: "Anotar e concluir",
      text: features.web_notices
        ? "Em Meu espaço: anote, escolha o peso e o horário, conclua ou tire. Só você vê."
        : "Em Meu espaço: anote, escolha o peso, conclua ou tire. Só você vê.",
      href: "/espaco",
    },
    {
      title: "Dias ativos e marcos",
      text: features.daily_goal
        ? "Em Meu jogo: dias seguidos, coringa da semana, histórico e sua meta de pontos."
        : "Em Meu jogo: dias seguidos, coringa da semana, marcos e histórico.",
      href: "/jogo",
    },
  ];
  if (features.challenges) {
    items.push({
      title: "Desafio em grupo",
      text: "Crie, mande o link do convite e marque os dias. Com 4 pessoas aparece o total do grupo, e quem continua vira turma.",
      href: "/desafios/novo",
    });
  }
  if (features.rooms) {
    items.push({
      title: "Bora junto",
      text: "Dentro de um desafio em andamento: 25 minutos focando ao mesmo tempo que o grupo.",
      href: "/",
    });
  }
  if (features.retrospective) {
    items.push({
      title: "Cartão do desafio",
      text: "Quando o desafio termina, a tela dele monta uma imagem para você compartilhar.",
      href: "/",
    });
  }
  const account = ["apelido"];
  if (features.whatsapp_linking) account.push("ligar o WhatsApp");
  if (features.web_notices) account.push("avisos no WhatsApp");
  if (features.evening_summary && features.single_game) account.push("resumo do fim do dia");
  account.push("sair ou apagar tudo");
  items.push({
    title: "Sua conta",
    text: `Em Conta: ${account.join(", ")}.`,
    href: "/conta",
  });
  return items;
}

export function whatsappCommands(features: ProductFeatures): Item[] {
  const items: Item[] = [
    {
      title: "Escreva ou grave um áudio",
      text: "O que você quer lembrar vira tarefa. Mensagem encaminhada também vale.",
    },
    { title: "Lembrete", text: "Responda Fiz, Adiar 15 min ou Hoje não." },
    { title: "LISTA", text: "Mostra as suas tarefas." },
    { title: "FIZ", text: "Marca uma tarefa como feita." },
    { title: "DESFAZ", text: "Volta a última mudança." },
    { title: "tira o pão", text: "Tira da lista a tarefa que você disser." },
    { title: "PESO", text: "Muda o peso de uma tarefa." },
  ];
  if (features.single_game) {
    items.push({ title: "PROGRESSO", text: "Mostra seus dias ativos." });
  }
  if (features.daily_goal) {
    items.push({ title: "META 5", text: "Escolhe sua meta de pontos do dia. SEM META tira." });
  }
  if (features.challenges) {
    items.push({ title: "DESAFIO", text: "Mostra o seu desafio e marca o dia." });
  }
  if (features.evening_summary && features.single_game) {
    items.push(
      { title: "RESUMO 20:00", text: "Muda o horário do resumo do fim do dia." },
      { title: "SEM RESUMO", text: "Desliga o resumo do fim do dia. COM RESUMO volta." },
    );
  }
  if (features.guilds) {
    items.push({
      title: "CRIAR GUILDA nome",
      text: "Cria uma guilda. ENTRAR código, RANKING e SAIR também valem.",
    });
  }
  if (features.nudge) {
    items.push({ title: "CONVIDAR", text: "Monta um convite pronto para você enviar." });
  }
  if (features.cards) {
    items.push({ title: "CARD", text: "Manda de novo o card do seu desafio." });
  }
  if (features.battery) {
    items.push({ title: "SEM BATERIA", text: "Para de perguntar sobre a sua bateria do dia." });
  }
  items.push(
    { title: "PAUSAR e VOLTAR", text: "Pausa os lembretes e volta com eles." },
    { title: "APAGAR", text: "Apaga os seus dados." },
    { title: "AJUDA", text: "Mostra os comandos." },
  );
  return items;
}

/** Abre a conversa com a Tehia; nulo sem número configurado. */
export function whatsappUrl(number: string | null): string | null {
  return number ? `https://wa.me/${number}` : null;
}
