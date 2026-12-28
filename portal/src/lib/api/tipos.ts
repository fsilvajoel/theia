/** Contratos JSON da API web. Nomes em snake_case, iguais aos campos do Python. */

export type Celebration = "none" | "short" | "milestone";

export interface Me {
  nickname: string | null;
  email: string;
  registered: boolean;
}

export interface Registration {
  adult: boolean;
  terms: boolean;
  nickname: string;
  /** Nome IANA do navegador; o servidor ignora o que não conhece. */
  timezone?: string;
}

export interface Task {
  id: string;
  text: string;
}

export interface TaskList {
  pending: Task[];
  done_today: Task[];
}

export interface Progress {
  active_days: number;
  active_last_30: number;
  streak: number;
  active_today: boolean;
}

/** Resposta de concluir tarefa e de marcar ou desmarcar um dia do desafio. */
export interface CompletionResult {
  celebration: Celebration;
  active_days: number;
  streak: number;
}

export type Topic = "estudos" | "leitura" | "idiomas" | "projeto" | "criacao";

export type Duration = 7 | 21;

export type Phase =
  | "aguardando"
  | "em_breve"
  | "aberto"
  | "fechado"
  | "encerrado";

export interface BoardRow {
  nickname: string;
  points: number;
  /** Nulo para quem lê e está fora das três primeiras posições. */
  position: number | null;
  is_me: boolean;
}

export interface FeedItem {
  id: string;
  nickname: string;
  /** Data `AAAA-MM-DD`. */
  day: string;
  claps: number;
  clapped_by_me: boolean;
}

export interface InvitePreview {
  topic: Topic;
  duration: Duration;
  /** Data `AAAA-MM-DD`. */
  starts_on: string;
  owner_nickname: string;
}

export interface ChallengeCard {
  id: string;
  topic: Topic;
  duration: Duration;
  owner_nickname: string;
  /** Número do dia do desafio. */
  day: number;
  phase: Phase;
  marked_today: boolean;
  /** Hoje no fuso de quem lê, `AAAA-MM-DD`. */
  today: string;
  /** Primeiro dia, `AAAA-MM-DD`. */
  starts_on: string;
}

export interface ChallengeView {
  /** Hoje no fuso de quem lê, `AAAA-MM-DD`. */
  today: string;
  card: ChallengeCard;
  is_owner: boolean;
  points: number;
  can_mark_yesterday: boolean;
  group_total: number | null;
  group_goal: number | null;
  board: BoardRow[];
  feed: FeedItem[];
  /** Preenchido só para o dono. */
  member_nicknames: string[];
  capacity: number;
  /** Só para o dono com liberação pendente. */
  release_code: string | null;
  next_id: string | null;
}
