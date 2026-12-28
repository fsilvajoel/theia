import { describe, expect, it } from "vitest";

import type { ChallengeView } from "../api/tipos";
import { markedOn, withClap, withMark } from "./marcacao";

const VIEW: ChallengeView = {
  today: "2027-01-11",
  card: {
    id: "c",
    topic: "leitura",
    duration: 7,
    owner_nickname: "ana",
    day: 3,
    phase: "aberto",
    marked_today: false,
    today: "2027-01-11",
    starts_on: "2027-01-09",
  },
  is_owner: false,
  points: 1,
  can_mark_yesterday: true,
  group_total: 9,
  group_goal: 17,
  board: [{ nickname: "leo", points: 1, position: 1, is_me: true }],
  feed: [
    {
      id: "m1",
      nickname: "ana",
      day: "2027-01-11",
      claps: 0,
      clapped_by_me: false,
    },
  ],
  member_nicknames: [],
  capacity: 4,
  release_code: null,
  next_id: null,
};

describe("marcação otimista", () => {
  it("marca hoje sem mexer no total do grupo e desfaz", () => {
    const marked = withMark(VIEW, "2027-01-11", true);
    expect(marked.card.marked_today).toBe(true);
    expect(marked.points).toBe(2);
    expect(marked.group_total).toBe(9);
    expect(markedOn(marked, "2027-01-11")).toBe(true);
    expect(withMark(marked, "2027-01-11", false)).toEqual(VIEW);
  });

  it("marcar ontem não marca hoje", () => {
    const marked = withMark(VIEW, "2027-01-10", true);
    expect(marked.card.marked_today).toBe(false);
    expect(marked.can_mark_yesterday).toBe(false);
  });

  it("não conta a mesma palma duas vezes", () => {
    const once = withClap(VIEW, "m1", true);
    expect(withClap(once, "m1", true).feed[0]?.claps).toBe(1);
  });
});
