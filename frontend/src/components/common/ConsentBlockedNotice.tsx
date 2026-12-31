import { ShieldOff } from 'lucide-react'
import { Link } from 'react-router-dom'

interface ConsentBlockedNoticeProps {
  message: string
}

export function ConsentBlockedNotice({ message }: ConsentBlockedNoticeProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-bg-secondary/60 p-3.5 text-xs text-text-secondary">
      <div className="flex items-start gap-2">
        <ShieldOff className="mt-0.5 h-4 w-4 shrink-0 text-status-warning" />
        <span>{message}</span>
      </div>
      <Link
        to="/settings"
        className="shrink-0 font-semibold text-accent-primary hover:underline"
      >
        Open Settings
      </Link>
    </div>
  )
}
