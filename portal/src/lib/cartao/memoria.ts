export const MAX_AGE_MS = 60_000;

/**
 * Imagens já buscadas nesta visita, para não repetir pedido (há limite no
 * servidor). `clear` descarta tudo, inclusive o que ainda está chegando. Vale
 * pouco tempo: alguém do grupo pode ter retirado a autorização.
 */
export class CardMemory<T> {
  private readonly ready = new Map<string, { value: T; at: number }>();
  private readonly pending = new Map<string, Promise<T | null>>();
  private generation = 0;

  constructor(
    private readonly release: (value: T) => void,
    private readonly now: () => number = Date.now,
  ) {}

  get(key: string): T | undefined {
    const known = this.ready.get(key);
    if (known === undefined) return undefined;
    if (this.now() - known.at < MAX_AGE_MS) return known.value;
    this.ready.delete(key);
    this.release(known.value);
    return undefined;
  }

  /** `null`: a memória foi descartada enquanto a resposta vinha. */
  load(key: string, fetcher: () => Promise<T>): Promise<T | null> {
    const known = this.get(key);
    if (known !== undefined) return Promise.resolve(known);
    const running = this.pending.get(key);
    if (running) return running;

    const startedAt = this.generation;
    const request = fetcher().then(
      (value) => {
        if (startedAt !== this.generation) {
          this.release(value);
          return null;
        }
        this.pending.delete(key);
        this.ready.set(key, { value, at: this.now() });
        return value;
      },
      (error: unknown) => {
        if (startedAt !== this.generation) return null;
        this.pending.delete(key);
        throw error;
      },
    );
    this.pending.set(key, request);
    return request;
  }

  clear(): void {
    this.generation += 1;
    this.ready.forEach(({ value }) => this.release(value));
    this.ready.clear();
    this.pending.clear();
  }
}
