import { describe, expect, it } from "vitest";

import type { TaskList } from "./api/tipos";
import { addPending, moveToDone, removePending } from "./tarefas";

const list: TaskList = {
  pending: [
    { id: "1", text: "regar" },
    { id: "2", text: "ler" },
  ],
  done_today: [],
};

describe("lista de tarefas", () => {
  it("leva a feita para o dia de hoje", () => {
    expect(moveToDone(list, "1")).toEqual({
      pending: [{ id: "2", text: "ler" }],
      done_today: [{ id: "1", text: "regar" }],
    });
  });

  it("ignora tarefa que já saiu", () => {
    expect(moveToDone(list, "9")).toBe(list);
  });

  it("descarta e acrescenta sem mexer no restante", () => {
    expect(removePending(list, "2").pending).toEqual([list.pending[0]]);
    expect(addPending(list, { id: "3", text: "andar" }).pending).toHaveLength(3);
  });
});
