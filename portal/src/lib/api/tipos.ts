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
  weight?: 1 | 3 | 5;
  /** Horário opcional, ISO 8601; ausente sem horário ou com os avisos desligados. */
  due?: string;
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
  points_today?: number;
  joker_held?: boolean;
  joker_available?: boolean;
  rescuable?: number;
}

export interface Milestone {
  days: number;
  reached: boolean;
  /** `AAAA-MM-DD`. */
  reached_on: string | null;
}

/** `GET /api/jogo`: o progresso pessoal da aba "Meu jogo". */
export interface Game {
  /** Hoje no fuso de quem lê, `AAAA-MM-DD`. */
  today: string;
  active_days: number;
  streak: number;
  active_today: boolean;
  longest_streak: number;
  points_today?: number;
  joker_held?: boolean;
  joker_available?: boolean;
  rescuable?: number;
  milestones: Milestone[];
  next_milestone: number | null;
  /** Dias ativos dos últimos 84, em ordem crescente. */
  history: string[];
}

/** Resposta de concluir tarefa e de marcar ou desmarcar um dia do desafio. */
export interface CompletionResult {
  celebration: Celebration;
  active_days: number;
  streak: number;
  points_today?: number;
  joker_held?: boolean;
  rescued?: boolean;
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

/** Item de `GET /desafios`: o cartão da tela "Juntos". */
export interface HomeCard extends ChallengeCard {
  /** Nulos com menos de 4 participantes. */
  group_total: number | null;
  group_goal: number | null;
  /** Só os de quem lê. */
  points: number;
  /** Quem está na sessão agora; nulo com as salas desligadas. */
  focusing: RoomPerson[] | null;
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
  /** Nulo na primeira rodada. */
  turma?: { rounds: number; board: BoardRow[] } | null;
}

/** `neutro`: "está focando" (padrão). `assunto`: frase pronta do assunto. */
export type RoomMode = "neutro" | "assunto";

export type RoomAnswer = "fiz" | "avancei" | "travei";

export interface RoomPerson {
  nickname: string;
  mode: RoomMode;
  is_me: boolean;
}

export interface LiveRoom {
  id: string;
  /** Instante ISO 8601 em que a sessão termina para todos. */
  ends_at: string;
  /** Só quem entrou, em ordem de entrada. */
  people: RoomPerson[];
  am_in: boolean;
}

/** A pergunta final, particular. */
export interface PendingQuestion {
  session_id: string;
  ended_at: string;
  mode: RoomMode;
  answer_until: string;
}

/**
 * `GET /api/desafios/{id}/sala` e `POST .../sala/entrar` (corpo `{mode}`).
 * 404 (inclusive com as salas desligadas): esconder o "Bora junto".
 * Recusa de entrada: 409 `desafio_fora_de_andamento`.
 */
export interface RoomView {
  topic: Topic;
  /** Dá para abrir ou entrar. */
  running: boolean;
  /** Hora do servidor, ISO 8601: o relógio conta a partir dela. */
  server_now: string;
  room: LiveRoom | null;
  pending: PendingQuestion | null;
}

/**
 * `POST /api/salas/{session_id}/sair` (sem corpo): 204; 404 se não está nela ou já terminou.
 * Quem sai some da lista e não recebe a pergunta final.
 *
 * `POST /api/salas/{session_id}/resposta` (corpo `{answer}`).
 * Recusas 409: `sessao_em_andamento`, `prazo_encerrado`, `ja_respondida`.
 */
export interface RoomAnswerResult {
  celebration: Celebration;
  active_days: number;
  streak: number;
  /** `AAAA-MM-DD` quando cabe "Marcar o dia" (rota `/marcar` do desafio). */
  mark_day: string | null;
}

/**
 * `GET /api/avisos` e `POST /api/avisos` (corpo `{on}`, 204).
 * `POST /api/avisos/desligar` (corpo `{token}`, sem login, 204 ou 404).
 */
export interface NoticeState {
  on: boolean;
}

/** Avisos no WhatsApp das tarefas da web. */
export interface WebNoticeState {
  linked: boolean;
  on: boolean;
}

export type LinkState = "waiting_code" | "waiting_phone" | "waiting_web";

export interface PendingLink {
  state: LinkState;
  /** Instante ISO 8601. */
  expires_at: string;
  /** Final do número que enviou o código; só em `waiting_web`. */
  phone_suffix: string | null;
  /** O número já tem cadastro: confirmar junta duas contas. */
  merges_accounts: boolean;
}

export interface WhatsappStatus {
  linked: boolean;
  phone_suffix: string | null;
  pending: PendingLink | null;
}

export interface LinkCode {
  code: string;
  /** Texto a enviar à Tehia. */
  message: string;
  whatsapp_url: string | null;
  expires_at: string;
}

/** Tamanho da imagem: stories (`alto`) ou conversa (`quadrado`). */
export type CardFormat = "alto" | "quadrado";

/** `GET /api/desafios/{id}/cartao`. */
export interface ShareCardInfo {
  available: boolean;
  /** `AAAA-MM-DD`. */
  available_from: string;
  /** Mesma informação da imagem; nulo antes do prazo. */
  text: string | null;
  /** Meu apelido pode aparecer no cartão. */
  authorized: boolean;
}

/** `review`: pagamento em conferência manual. */
export type ChargeState = "none" | "open" | "paid" | "review";

/**
 * `GET` e `POST /api/desafios/{id}/cobranca` (corpo `{document}`) e
 * `POST .../cobranca/conferir`. 404 (inclusive com a cobrança desligada): vale
 * só o código de liberação.
 * Recusas: 409 `ja_liberado`, 422 `documento_invalido`,
 * 503 `pagamento_indisponivel`, 429.
 */
export interface Charge {
  state: ChargeState;
  amount_cents: number;
  copy_paste: string | null;
  /** PNG em base64. */
  qr_png_base64: string | null;
  /** Instante ISO 8601. */
  expires_at: string | null;
}

/** `GET /api/entrar/modo`: o que a tela de entrar oferece. */
export interface LoginModes {
  email_link: boolean;
  password: boolean;
}

/** `GET /api/resumo`: o resumo do fim do dia desta conta. */
export interface SummaryState {
  on: boolean;
  /** `HH:MM`, entre 12:00 e 23:55. */
  time: string;
  /** A pergunta já apareceu para esta pessoa, aqui ou em outro canal. */
  asked: boolean;
}

/** `GET /api/recursos`: o que está ligado nesta instalação. */
export interface ProductFeatures {
  /** Só dígitos; nulo sem número configurado. */
  whatsapp_number: string | null;
  muse_url: string | null;
  challenges: boolean;
  rooms: boolean;
  retrospective: boolean;
  whatsapp_linking: boolean;
  web_notices: boolean;
  single_game: boolean;
  daily_goal: boolean;
  evening_summary: boolean;
  guilds: boolean;
  cards: boolean;
  nudge: boolean;
  battery: boolean;
  /** Desta conta. */
  admin: boolean;
}
