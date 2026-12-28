import type { CardFormat } from "../api/tipos";

/** O que é meu no cartão; tudo desligado por padrão. */
export interface CardOptions {
  points: boolean;
  nickname: boolean;
}

function query({ points, nickname }: CardOptions): string {
  return `pontos=${points ? 1 : 0}&apelido=${nickname ? 1 : 0}`;
}

/** Caminho para `api()`, sem o prefixo `/api`. */
export function infoPath(challengeId: string, options: CardOptions): string {
  return `/desafios/${challengeId}/cartao?${query(options)}`;
}

export function imagePath(
  challengeId: string,
  format: CardFormat,
  options: CardOptions,
): string {
  return `/desafios/${challengeId}/cartao.png?formato=${format}&${query(options)}`;
}

/** Identifica uma combinação já buscada. */
export function cardKey(format: CardFormat, options: CardOptions): string {
  return `${format}&${query(options)}`;
}
