import { describe, expect, it } from "vitest";

import type { Progress } from "../api/tipos";
import { withResult } from "./progresso";

const progress: Progress = {
  active_days: 3,
  active_last_30: 3,
  streak: 1,
  active_today: false,
};

describe("progresso depois de marcar", () => {
  it("usa os números devolvidos", () => {
    expect(
      withResult(progress, {
        celebration: "short",
        active_days: 4,
        streak: 2,
      }),
    ).toEqual({ ...progress, active_days: 4, streak: 2 });
  });

  it("sem números, pede nova leitura", () => {
    expect(withResult(progress, undefined)).toBeNull();
    expect(withResult(null, { active_days: 1, streak: 1 })).toBeNull();
  });
});
