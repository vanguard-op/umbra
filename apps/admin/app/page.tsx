/**
 * Boot screen for the Trust and Safety console.
 *
 * It confirms the console shell is serving with the token theme applied in both
 * modes.
 */
export default function BootPage() {
  return (
    <div className="flex min-h-svh flex-col bg-surface text-text-primary">
      <header className="flex items-center justify-between gap-4 px-6 pt-6">
        <span className="font-display text-heading-2">Umbra</span>
        <span className="font-mono text-caption text-text-secondary">
          Staff console
        </span>
      </header>

      <main className="flex flex-1 flex-col justify-center gap-6 px-6 py-8">
        <h1 className="font-display text-display-1">Trust &amp; Safety</h1>
        <p className="flex items-center gap-2 text-caption text-text-secondary">
          <span aria-hidden="true" className="size-2 rounded-full bg-sage-500" />
          Staff console is running
        </p>
      </main>
    </div>
  );
}
