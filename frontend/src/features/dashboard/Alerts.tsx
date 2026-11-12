import { Link } from 'react-router'
import type { Alert } from '../../api/dashboard'
import { cardClass } from '../../components/styles'
import { keepAmountsTogether } from '../../lib/text'

const SEVERITY: Record<Alert['severity'], { label: string; mark: string; bar: string }> = {
  critical: { label: 'Urgent', mark: '▲', bar: 'bg-red-600 dark:bg-red-500' },
  warning: { label: 'À surveiller', mark: '●', bar: 'bg-amber-500 dark:bg-amber-400' },
  info: { label: 'Information', mark: '○', bar: 'bg-stone-400 dark:bg-stone-600' },
}

function AlertRow({ alert }: { alert: Alert }) {
  const severity = SEVERITY[alert.severity]
  const body = (
    <div className="flex gap-3 px-3 py-2.5">
      <span className={`w-1 shrink-0 rounded-full ${severity.bar}`} aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
          <span aria-hidden="true">{severity.mark} </span>
          {severity.label}
        </p>
        <p className="font-bold">{alert.title}</p>
        <p className="text-sm text-stone-700 dark:text-stone-300">{keepAmountsTogether(alert.message)}</p>
      </div>
      {alert.item_id !== null && <span className="self-center text-stone-400">›</span>}
    </div>
  )
  return alert.item_id !== null ? <Link to={`/stock/${alert.item_id}`}>{body}</Link> : body
}

export function Alerts({ alerts }: { alerts: Alert[] }) {
  if (alerts.length === 0) {
    return (
      <p className={`${cardClass} px-3 py-4 text-sm text-stone-600 dark:text-stone-400`}>
        Aucune alerte : rien à signaler pour l'instant.
      </p>
    )
  }
  return (
    <ul className={`${cardClass} divide-y divide-stone-200 dark:divide-stone-800`}>
      {alerts.map((alert, index) => (
        <li key={`${alert.kind}-${alert.title}-${index}`}>
          <AlertRow alert={alert} />
        </li>
      ))}
    </ul>
  )
}
