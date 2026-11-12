import { useNavigate } from 'react-router'
import type { Item } from '../../api/items'
import { cardClass } from '../../components/styles'
import { CATEGORY_LABELS } from '../../lib/labels'
import { formatCents } from '../../lib/money'
import { StatusSelect } from './StatusSelect'

const th = 'px-3 py-2 text-left text-xs font-bold tracking-widest uppercase whitespace-nowrap'
const td = 'px-3 py-2 whitespace-nowrap'

/** Vue tableau : une ligne par pièce, défilement horizontal sur téléphone. */
export function ItemTable({ items }: { items: Item[] }) {
  const navigate = useNavigate()

  return (
    <div className={`${cardClass} overflow-x-auto`}>
      <table className="w-full text-sm">
        <thead className="border-b border-stone-200 text-stone-500 dark:border-stone-800 dark:text-stone-400">
          <tr>
            <th className={th}>N°</th>
            <th className={th}>Pièce</th>
            <th className={th}>Statut</th>
            <th className={`${th} text-right`}>Achat</th>
            <th className={`${th} text-right`}>Frais</th>
            <th className={`${th} text-right`}>Revient</th>
            <th className={`${th} text-right`}>Jours</th>
            <th className={th}>Lieu</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-stone-200 dark:divide-stone-800">
          {items.map((item) => (
            <tr
              key={item.id}
              onClick={() => navigate(`/stock/${item.id}`)}
              className="cursor-pointer hover:bg-stone-50 dark:hover:bg-stone-800/50"
            >
              <td className={`${td} text-stone-500 tabular-nums`}>{item.register_number}</td>
              <td className={`${td} max-w-64 truncate font-semibold`}>
                {item.title}
                <span className="ml-2 font-normal text-stone-500">
                  {CATEGORY_LABELS[item.category]}
                </span>
              </td>
              <td className={td}>
                <StatusSelect itemId={item.id} status={item.status} />
              </td>
              <td className={`${td} text-right tabular-nums`}>{formatCents(item.purchase_price)}</td>
              <td className={`${td} text-right tabular-nums`}>{formatCents(item.expenses_total)}</td>
              <td className={`${td} text-right font-semibold tabular-nums`}>
                {formatCents(item.cost_price)}
              </td>
              <td className={`${td} text-right tabular-nums`}>{item.days_in_stock}</td>
              <td className={`${td} text-stone-600 dark:text-stone-400`}>{item.location ?? '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
