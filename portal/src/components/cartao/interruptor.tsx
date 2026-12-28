/** Interruptor com rótulo: um botão só, a linha toda é tocável. */
export function Interruptor({
  label,
  checked,
  busy = false,
  describedBy,
  onChange,
}: {
  label: string;
  checked: boolean;
  /** Ignora toques sem perder o foco. */
  busy?: boolean;
  describedBy?: string;
  onChange: (on: boolean) => void;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-disabled={busy}
      aria-describedby={describedBy}
      onClick={() => {
        if (!busy) onChange(!checked);
      }}
      className="group flex min-h-11 w-full items-center justify-between gap-3 rounded-lg text-left text-base font-medium outline-none focus-visible:ring-3 focus-visible:ring-ring/50 aria-disabled:opacity-50"
    >
      {label}
      <span
        aria-hidden
        className="flex h-7 w-12 shrink-0 items-center rounded-full bg-muted-foreground p-1 transition-colors group-aria-checked:bg-primary"
      >
        <span className="size-5 rounded-full bg-card transition-transform group-aria-checked:translate-x-5" />
      </span>
    </button>
  );
}
