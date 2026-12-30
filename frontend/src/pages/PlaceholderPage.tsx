import type { LucideIcon } from 'lucide-react'

interface PlaceholderPageProps {
  title: string
  description: string
  icon: LucideIcon
}

export function PlaceholderPage({ title, description, icon: Icon }: PlaceholderPageProps) {
  return (
    <section className="mx-auto max-w-4xl">
      <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-6 sm:p-8 shadow-[var(--shadow-panel)]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-accent-soft text-accent-primary">
              <Icon className="h-6 w-6" strokeWidth={1.9} />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight text-text-primary sm:text-2xl">
                {title}
              </h1>
              <p className="mt-1 text-sm text-text-secondary">{description}</p>
            </div>
          </div>

          <span className="inline-flex items-center rounded-full border border-border-subtle bg-bg-secondary px-3 py-1 text-xs font-semibold text-accent-primary">
            Coming soon
          </span>
        </div>

        <div className="mt-6 rounded-xl border border-dashed border-border-subtle bg-bg-secondary/60 p-6 text-center">
          <p className="text-sm font-medium text-text-primary">
            {title} — Coming soon
          </p>
          <p className="mt-1 text-xs text-text-secondary">
            This route is wired into the shared Mandate Intelligence + Recovery shell. Screen content will be added in the next milestone.
          </p>
        </div>
      </div>
    </section>
  )
}
