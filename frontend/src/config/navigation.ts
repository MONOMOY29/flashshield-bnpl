import type { LucideIcon } from 'lucide-react'
import {
  BarChart3,
  CheckCircle2,
  Clock,
  CreditCard,
  Home,
  Search,
  Send,
  Settings,
  ShieldCheck,
} from 'lucide-react'

export interface NavItem {
  id: string
  label: string
  path: string
  icon: LucideIcon
  description: string
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: 'overview',
    label: 'Overview',
    path: '/',
    icon: Home,
    description: 'UPI recurring-mandate protection summary and operational status.',
  },
  {
    id: 'mandates',
    label: 'Mandate Intelligence',
    path: '/mandates',
    icon: CreditCard,
    description: 'Active UPI mandates, behavioural baselines, and recurring debit schedules.',
  },
  {
    id: 'incoming-debit',
    label: 'Incoming Debit Request',
    path: '/incoming-debit',
    icon: Send,
    description: 'Simulate pre-debit authorization checks with flat POST /analyze fields.',
  },
  {
    id: 'investigation',
    label: 'Risk Investigation',
    path: '/investigation',
    icon: Search,
    description: 'Explainable anomaly review with supporting evidence and counter-evidence.',
  },
  {
    id: 'timeline',
    label: 'Transaction Timeline',
    path: '/timeline',
    icon: Clock,
    description: 'Chronological ledger of mandate events, deviations, and review updates.',
  },
  {
    id: 'recovery',
    label: 'Recovery Ring',
    path: '/recovery',
    icon: ShieldCheck,
    description: 'Guided incident intake, UTR verification, and evidence packet preparation.',
  },
  {
    id: 'approvals',
    label: 'Approval Centre',
    path: '/approvals',
    icon: CheckCircle2,
    description: 'Human-in-the-loop review queue for sensitive escalation actions.',
  },
  {
    id: 'analytics',
    label: 'Analytics',
    path: '/analytics',
    icon: BarChart3,
    description: 'Risk distribution, anomaly categories, and evaluation metrics.',
  },
  {
    id: 'settings',
    label: 'Settings',
    path: '/settings',
    icon: Settings,
    description: 'Theme preferences, consent controls, and prototype data disclosures.',
  },
]
