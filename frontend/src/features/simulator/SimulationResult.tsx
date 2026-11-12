import type { Simulation } from '../../api/simulate'
import { cardClass } from '../../components/styles'
import { formatBasisPoints, formatCents } from '../../lib/money'

function Line({ label, amount, strong }: { label: string; amount: number; strong?: boolean }) {
  return (
    <div className={`flex justify-between gap-3 py-1 ${strong ? 'font-bold' : ''}`}>
      <span className={strong ? '' : 'text-stone-600 dark:text-stone-400'}>{label}</span>
      <span className="tabular-nums">{formatCents(amount)}</span>
    </div>
  )
}

/** Net simulé, son détail, et les repères utiles pour décider. */
export function SimulationResult({
  result,
  showMaxPurchase,
  stale,
}: {
  result: Simulation
  showMaxPurchase: boolean
  stale: boolean
}) {
  const belowTarget = result.net < result.min_net_target
  return (
    <div className={`${cardClass} p-3 transition-opacity ${stale ? 'opacity-60' : ''}`} aria-live="polite">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold tracking-widest text-stone-500 uppercase">Net estimé</p>
          <p className="text-3xl font-extrabold tabular-nums">{formatCents(result.net)}</p>
          {!result.income_tax_included && (
            <p className="text-xs text-stone-500">hors impôt sur le revenu</p>
          )}
        </div>
        <p className="pt-1 text-right text-sm font-semibold">
          <span aria-hidden="true">{belowTarget ? '▲ ' : '● '}</span>
          {belowTarget ? 'Sous' : 'Au-dessus de'} ton objectif de {formatCents(result.min_net_target)}
        </p>
      </div>

      <div className="mt-3 border-t border-stone-200 pt-2 text-sm dark:border-stone-800">
        <Line label="Encaissé" amount={result.revenue} />
        <Line
          label={`− Prélèvements (${formatBasisPoints(
            result.rate_social_bp + result.rate_income_tax_bp + result.rate_training_bp,
          )})`}
          amount={result.levies.total}
        />
        <Line label="− Coût de revient" amount={result.cost_price} />
        {result.platform_fees > 0 && <Line label="− Commission" amount={result.platform_fees} />}
        {result.shipping_cost > 0 && <Line label="− Port payé" amount={result.shipping_cost} />}
        <Line label="= Net" amount={result.net} strong />
      </div>

      <dl className="mt-2 space-y-1 border-t border-stone-200 pt-2 text-sm dark:border-stone-800">
        {showMaxPurchase && (
          <div className="flex justify-between gap-3 font-semibold">
            <dt>Prix d'achat maximum</dt>
            <dd className="tabular-nums">
              {result.max_purchase_price === null
                ? 'objectif hors d’atteinte'
                : formatCents(result.max_purchase_price)}
            </dd>
          </div>
        )}
        {result.break_even_price !== null && (
          <div className="flex justify-between gap-3">
            <dt className="text-stone-600 dark:text-stone-400">Prix point mort (net = 0)</dt>
            <dd className="tabular-nums">{formatCents(result.break_even_price)}</dd>
          </div>
        )}
        {result.net_margin_bp !== null && (
          <div className="flex justify-between gap-3">
            <dt className="text-stone-600 dark:text-stone-400">Marge nette · rendement</dt>
            <dd className="tabular-nums">
              {formatBasisPoints(result.net_margin_bp)}
              {result.yield_bp !== null && ` · ${formatBasisPoints(result.yield_bp)}`}
            </dd>
          </div>
        )}
      </dl>

      {result.reference && (
        <p className="mt-2 border-t border-stone-200 pt-2 text-sm dark:border-stone-800">
          <span className="font-semibold">Marché :</span> médiane{' '}
          {formatCents(result.reference.median)} ({formatCents(result.reference.min)} à{' '}
          {formatCents(result.reference.max)}, {result.reference.count} relevé
          {result.reference.count > 1 ? 's' : ''})
        </p>
      )}
    </div>
  )
}
