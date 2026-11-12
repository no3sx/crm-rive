import type { MonthTotals as Totals } from '../../api/sales'
import { cardClass } from '../../components/styles'
import { formatMonth } from '../../lib/dates'
import { formatCents } from '../../lib/money'

function Detail({ label, amount }: { label: string; amount: number }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-stone-600 dark:text-stone-400">{label}</dt>
      <dd className="tabular-nums">{formatCents(amount)}</dd>
    </div>
  )
}

/** Totaux d'un mois : du chiffre d'affaires au net, frais généraux déduits. */
export function MonthTotals({ totals }: { totals: Totals }) {
  return (
    <article className={`${cardClass} p-3`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-bold first-letter:uppercase">{formatMonth(totals.month)}</h3>
          <p className="text-sm text-stone-600 dark:text-stone-400">
            {totals.sales_count} vente{totals.sales_count > 1 ? 's' : ''}
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs font-bold tracking-widest text-stone-500 uppercase">Net du mois</p>
          <p className="text-2xl font-extrabold tabular-nums">{formatCents(totals.net)}</p>
        </div>
      </div>
      <dl className="mt-3 space-y-1 border-t border-stone-200 pt-3 text-sm dark:border-stone-800">
        <Detail label="Chiffre d'affaires" amount={totals.revenue} />
        <Detail label="Prélèvements" amount={totals.levies} />
        <Detail label="Net des ventes" amount={totals.sales_net} />
        {totals.general_expenses > 0 && (
          <Detail label="Frais généraux" amount={totals.general_expenses} />
        )}
      </dl>
    </article>
  )
}
