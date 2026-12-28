/** Como a tela fica enquanto a API confirma. O total do grupo é só do servidor. */
import type { ChallengeView } from "../api/tipos";

export function myNickname(view: ChallengeView): string | null {
  return view.board.find((row) => row.is_me)?.nickname ?? null;
}

export function markedOn(view: ChallengeView, day: string): boolean {
  const me = myNickname(view);
  return view.feed.some((item) => item.nickname === me && item.day === day);
}

export function withMark(
  view: ChallengeView,
  day: string,
  on: boolean,
): ChallengeView {
  const me = myNickname(view);
  const step = on ? 1 : -1;
  const isToday = day === view.today;
  const others = view.feed.filter(
    (item) => item.nickname !== me || item.day !== day,
  );
  const mine =
    on && me !== null
      ? [
          {
            id: `local:${day}`,
            nickname: me,
            day,
            claps: 0,
            clapped_by_me: false,
          },
        ]
      : [];

  return {
    ...view,
    card: isToday ? { ...view.card, marked_today: on } : view.card,
    can_mark_yesterday: isToday ? view.can_mark_yesterday : !on,
    points: view.points + step,
    board: view.board.map((row) =>
      row.is_me ? { ...row, points: row.points + step } : row,
    ),
    feed: [...mine, ...others],
  };
}

export function withClap(
  view: ChallengeView,
  markId: string,
  on: boolean,
): ChallengeView {
  return {
    ...view,
    feed: view.feed.map((item) =>
      item.id === markId && item.clapped_by_me !== on
        ? { ...item, clapped_by_me: on, claps: item.claps + (on ? 1 : -1) }
        : item,
    ),
  };
}
