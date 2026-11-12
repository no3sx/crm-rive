import { Link, useNavigate } from 'react-router'
import type { Sale } from '../../api/sales'
import { cardClass } from '../../components/styles'
import { formatDate } from '../../lib/dates'
import { formatBasisPoints, formatCents } from '../../lib/money'

const th = 'px-3 py-2 text-left text-xs font-bold tracking-widest uppercase whitespace-nowrap'
const td = 'px-3 py-2.5 whitespace-nowrap'

/** Ventes avec leur net : liste compacte sur téléphone, tableau complet sur grand écran. */
export function SalesTable({ sales }: { sales: Sale[] }) {
  const navigate = useNavigate()

  return (
    <>
      <ul className={`${cardClass} divide-y divide-stone-200 sm:hidden dark:divide-stone-800`}>
        {sales.map((sale) => (
          <li key={sale.id}>
            <Link to={`/stock/${sale.item_id}`} className="flex items-center gap-3 px-3 py-2.5">
              <div className="min-w-0 flex-1">
                <p className="truncate font-semibold">{sale.item_title}</p>
                <p className="truncate text-sm text-stone-600 dark:text-stone-400">
                  {formatDate(sale.sale_date)} · {sale.channel} · {formatCents(sale.revenue)}
                </p>
              </div>
              <div className="text-right">
                <p className="font-bold tabular-nums">{formatCents(sale.net)}</p>
                {sale.net_margin_bp !== null && (
                  <p className="text-sm text-stone-600 tabular-nums dark:text-stone-400">
                    {formatBasisPoints(sale.net_margin_bp)}
                  </p>
                )}
              </div>
            </Link>
          </li>
        ))}
      </ul>

      <div className={`${cardClass} hidden overflow-x-auto sm:block`}>
        <table className="w-full text-sm">
          <thead className="border-b border-stone-200 text-stone-500 dark:border-stone-800 dark:text-stone-400">
            <tr>
              <th className={th}>Date</th>
              <th className={th}>Pièce</th>
              <th className={th}>Canal</th>
              <th className={`${th} text-right`}>Encaissé</th>
              <th className={`${th} text-right`}>Prélèvements</th>
              <th className={`${th} text-right`}>Revient</th>
              <th className={`${th} text-right`}>Net</th>
              <th className={`${th} text-right`}>Marge</th>
              <th className={`${th} text-right`}>Jours</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-stone-200 dark:divide-stone-800">
            {sales.map((sale) => (
              <tr
                key={sale.id}
                onClick={() => navigate(`/stock/${sale.item_id}`)}
                className="cursor-pointer hover:bg-stone-50 dark:hover:bg-stone-800/50"
              >
                <td className={td}>{formatDate(sale.sale_date)}</td>
                <td className={`${td} max-w-64 truncate font-semibold`}>{sale.item_title}</td>
                <td className={`${td} first-letter:uppercase`}>{sale.channel}</td>
                <td className={`${td} text-right tabular-nums`}>{formatCents(sale.revenue)}</td>
                <td className={`${td} text-right tabular-nums`}>
                  {formatCents(sale.levies.total)}
                </td>
                <td className={`${td} text-right tabular-nums`}>{formatCents(sale.cost_price)}</td>
                <td className={`${td} text-right font-bold tabular-nums`}>
                  {formatCents(sale.net)}
                </td>
                <td className={`${td} text-right tabular-nums`}>
                  {sale.net_margin_bp === null ? '—' : formatBasisPoints(sale.net_margin_bp)}
                </td>
                <td className={`${td} text-right tabular-nums`}>{sale.days_in_stock ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
