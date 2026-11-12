import type { Gauge } from '../../api/dashboard'
import { cardClass } from '../../components/styles'
import { formatBasisPoints, formatCents } from '../../lib/money'

type Level = 'ok' | 'warning' | 'danger'

// Le remplissage porte la gravité ; la piste est un ton clair de la même couleur.
const BAR: Record<Level, { fill: string; track: string }> = {
  ok: { fill: 'bg-stone-900 dark:bg-stone-100', track: 'bg-stone-200 dark:bg-stone-800' },
  warning: { fill: 'bg-amber-500 dark:bg-amber-400', track: 'bg-amber-100 dark:bg-amber-950' },
  danger: { fill: 'bg-red-600 dark:bg-red-500', track: 'bg-red-100 dark:bg-red-950' },
}

function levelOf(gauge: Gauge): Level {
  if (gauge.upper_exceeded || (gauge.alert_percent ?? 0) >= 100) return 'danger'
  return gauge.alert_percent === null ? 'ok' : 'warning'
}

/** L'état est toujours écrit en toutes lettres : la couleur seule ne suffit pas. */
function stateOf(gauge: Gauge): string | null {
  if (gauge.upper_exceeded) return 'Seuil majoré dépassé'
  if (gauge.alert_percent === null) return null
  return gauge.alert_percent >= 100 ? 'Seuil atteint' : `Palier de ${gauge.alert_percent} % atteint`
}

function ThresholdGauge({ gauge }: { gauge: Gauge }) {
  const level = levelOf(gauge)
  const state = stateOf(gauge)
  const width = Math.min(100, gauge.percent_bp / 100)

  return (
    <div className={`${cardClass} p-3`}>
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="font-bold">{gauge.label}</h3>
        <span className="font-bold tabular-nums">{formatBasisPoints(gauge.percent_bp)}</span>
      </div>
      <div
        role="meter"
        aria-label={gauge.label}
        aria-valuemin={0}
        aria-valuemax={gauge.limit}
        aria-valuenow={Math.min(gauge.revenue, gauge.limit)}
        aria-valuetext={`${formatCents(gauge.revenue)} sur ${formatCents(gauge.limit)}`}
        className={`mt-2 h-2 overflow-hidden rounded-full ${BAR[level].track}`}
      >
        <div className={`h-full rounded-full ${BAR[level].fill}`} style={{ width: `${width}%` }} />
      </div>
      <p className="mt-2 text-sm text-stone-600 tabular-nums dark:text-stone-400">
        {formatCents(gauge.revenue)} de {gauge.basis} sur {formatCents(gauge.limit)}
        {gauge.prorated && ' (prorata de la première année)'}
        {gauge.upper_limit !== null && ` · seuil majoré ${formatCents(gauge.upper_limit)}`}
      </p>
      {state && (
        <p className="mt-1 text-sm font-bold">
          <span aria-hidden="true">{level === 'danger' ? '▲ ' : '● '}</span>
          {state}
        </p>
      )}
    </div>
  )
}

export function Gauges({ gauges }: { gauges: Gauge[] }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {gauges.map((gauge) => (
        <ThresholdGauge key={gauge.key} gauge={gauge} />
      ))}
    </div>
  )
}
