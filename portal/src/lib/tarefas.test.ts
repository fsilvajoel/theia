import { describe, expect, it } from "vitest";

import type { CompletionResult, TaskList } from "./api/tipos";
import {
  add,
  celebrate,
  createError,
  fail,
  forgetSaving,
  keepMilestone,
  load,
  start,
  succeed,
  tapAllowed,
  vanish,
  visible,
  type Board,
} from "./tarefas";

const a = { id: "a", text: "regar" };
const b = { id: "b", text: "ler" };
const c = { id: "c", text: "andar" };
const list: TaskList = { pending: [a, b, c], done_today: [] };

const ids = (board: Board) => visible(board).map((task) => task.id);
const fresh = () => load(null, list);

describe("remoção otimista", () => {
  it("tira a tarefa no toque, antes da resposta", () => {
    expect(ids(start(fresh(), "b", "done"))).toEqual(["a", "c"]);
    expect(ids(start(fresh(), "b", "discard"))).toEqual(["a", "c"]);
  });

  it("no erro, devolve à posição original", () => {
    const board = fail(start(fresh(), "b", "done"), "b", "done");
    expect(ids(board)).toEqual(["a", "b", "c"]);
    expect(board.rows.b).toEqual({ action: "done", status: "error" });
  });

  it("envios em andamento não interferem entre si", () => {
    const both = start(start(fresh(), "a", "done"), "b", "discard");
    expect(ids(fail(both, "a", "done"))).toEqual(["a", "c"]);
    expect(ids(succeed(both, a, "done"))).toEqual(["c"]);
  });

  it("404 em A não repõe nem reabilita B", () => {
    const board = vanish(
      start(start(fresh(), "a", "done"), "b", "done"),
      "a",
      "done",
    );
    expect(ids(board)).toEqual(["c"]);
    expect(board.rows.b?.status).toBe("saving");
    expect(ids(load(board, list))).toEqual(["c"]);
    expect(board.done).toEqual([]);
  });

  it("lista antiga não repõe tarefa já feita nem perde o feito de hoje", () => {
    const board = load(succeed(start(fresh(), "a", "done"), a, "done"), list);
    expect(ids(board)).toEqual(["b", "c"]);
    expect(board.done).toEqual([a]);
    expect(load(board, { pending: [b, c], done_today: [a] }).done).toEqual([a]);
  });

  it("descartada não entra no feito de hoje", () => {
    expect(succeed(fresh(), a, "discard").done).toEqual([]);
  });

  it("ao sair da tela, esquece só o que estava em andamento", () => {
    const board = start(succeed(fresh(), a, "done"), "b", "done");
    expect(ids(forgetSaving(board))).toEqual(["b", "c"]);
  });

  it("acrescenta tarefa nova uma vez só", () => {
    const board = add(add(fresh(), { id: "d", text: "x" }), { id: "d", text: "x" });
    expect(ids(board)).toEqual(["a", "b", "c", "d"]);
  });
});

describe("comemoração", () => {
  const result = (
    celebration: CompletionResult["celebration"],
    active_days: number,
  ): CompletionResult => ({ celebration, active_days, streak: 1 });
  const milestone = { celebration: "milestone" as const, active_days: 7 };

  it("marco não dá lugar a festa curta nem some no toque seguinte", () => {
    expect(celebrate(milestone, result("short", 7))).toBe(milestone);
    expect(celebrate(milestone, result("none", 7))).toBe(milestone);
    expect(keepMilestone(milestone)).toBe(milestone);
  });

  it("festa curta sai no toque seguinte; marco novo substitui", () => {
    expect(keepMilestone({ celebration: "short", active_days: 2 })).toBeNull();
    expect(celebrate(milestone, result("milestone", 21))?.active_days).toBe(21);
  });
});

describe("toque duplo", () => {
  it("ignora o toque por 400 ms depois que uma linha sai", () => {
    expect(tapAllowed(null, 0)).toBe(true);
    expect(tapAllowed(1000, 1001)).toBe(false);
    expect(tapAllowed(1000, 1399)).toBe(false);
    expect(tapAllowed(1000, 1400)).toBe(true);
  });
});

describe("tarefa não anotada", () => {
  it("separa texto inválido, limite de pendentes e o resto", () => {
    expect(createError("texto_invalido")).toBe("invalid");
    expect(createError("limite_de_tarefas")).toBe("limit");
    expect(createError("corpo_grande_demais")).toBe("save");
  });
});
