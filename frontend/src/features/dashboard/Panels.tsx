import { Link } from 'react-router'
import type { ChannelTotals, Dashboard, Projection, UrssafReminder } from '../../api/dashboard'
import { cardClass } from '../../components/styles'
import { formatDate } from '../../lib/dates'
import { STATUS_LABELS, options } from '../../lib/labels'
import { formatCents } from '../../lib/money'

function Tile({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <div className={`${cardClass} p-3`}>
      <p className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
        {label}
      </p>
      <p className="mt-1 text-xl font-bold tabular-nums">{value}</p>
      {detail && <p className="text-sm text-stone-600 dark:text-stone-400">{detail}</p>}
    </div>
  )
}

/** Indicateurs de l'année : stock immobilisé et rythme des ventes. */
export function Kpis({ data }: { data: Dashboard }) {
  const pieces = (count: number) => `${count} pièce${count > 1 ? 's' : ''}`
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <Tile
        label="Capital en stock"
        value={formatCents(data.stock_value)}
        detail={pieces(data.stock_count)}
      />
      <Tile
        label="Ventes de l'année"
        value={String(data.sales_count_year)}
        detail={formatCents(data.thresholds.goods_revenue)}
      />
      <Tile
        label="Net moyen par pièce"
        value={data.average_net_per_sale === null ? '—' : formatCents(data.average_net_per_sale)}
      />
      <Tile
        label="Délai moyen de vente"
        value={data.average_days_to_sell === null ? '—' : `${data.average_days_to_sell} j`}
      />
    </div>
  )
}

export function StatusCounts({ counts }: { counts: Dashboard['items_by_status'] }) {
  return (
    <dl className={`${cardClass} grid grid-cols-2 gap-x-4 px-3 py-1 sm:grid-cols-3`}>
      {options(STATUS_LABELS).map(([status, label]) => (
        <div key={status} className="flex items-baseline justify-between gap-2 py-2">
          <dt className="text-sm text-stone-600 dark:text-stone-400">{label}</dt>
          <dd className="font-bold tabular-nums">{counts[status] ?? 0}</dd>
        </div>
      ))}
    </dl>
  )
}

function ProjectionColumn({ label, projection }: { label: string; projection: Projection }) {
  return (
    <div className="p-3">
      <p className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
        {label}
      </p>
      {projection.count === 0 ? (
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">Aucun prix renseigné.</p>
      ) : (
        <>
          <p className="mt-1 text-xl font-bold tabular-nums">{formatCents(projection.revenue)}</p>
          <p className="text-sm tabular-nums">
            Net estimé <span className="font-semibold">{formatCents(projection.net)}</span>
          </p>
          <p className="text-sm text-stone-600 dark:text-stone-400">
            {projection.count} pièce{projection.count > 1 ? 's' : ''}
            {projection.missing > 0 && ` · ${projection.missing} sans ce prix`}
          </p>
        </>
      )}
    </div>
  )
}

/** Ce que rapporterait le stock vendu au prix affiché, ou au prix cible. */
export function StockProjection({ data }: { data: Dashboard }) {
  return (
    <div className={cardClass}>
      <div className="grid grid-cols-2 divide-x divide-stone-200 dark:divide-stone-800">
        <ProjectionColumn label="Au prix affiché" projection={data.projection_listed} />
        <ProjectionColumn label="Au prix cible" projection={data.projection_target} />
      </div>
      <p className="border-t border-stone-200 px-3 py-2 text-xs text-stone-500 dark:border-stone-800">
        Pièces non vendues. Net après cotisations et coût de revient, aux taux du jour, sans
        commission ni port{data.income_tax_included ? '' : ', hors impôt sur le revenu'}.
      </p>
    </div>
  )
}

function Amount({ label, amount }: { label: string; amount: string }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-stone-600 dark:text-stone-400">{label}</dt>
      <dd className="tabular-nums">{amount}</dd>
    </div>
  )
}

/** Prochaine déclaration URSSAF : période, échéance, chiffre d'affaires à reporter. */
export function UrssafCard({ reminder }: { reminder: UrssafReminder }) {
  const services =
    reminder.estimated_services_contributions === null
      ? 'non estimées'
      : formatCents(reminder.estimated_services_contributions)
  return (
    <div className={`${cardClass} p-3`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-bold">
            Du {formatDate(reminder.period_start)} au {formatDate(reminder.period_end)}
          </h3>
          <p className="text-sm text-stone-600 dark:text-stone-400">
            Déclaration {reminder.frequency} ·{' '}
            {reminder.period_complete ? 'période terminée, à déclarer' : 'période en cours'}
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs font-bold tracking-widest text-stone-500 uppercase">Avant le</p>
          <p className="font-bold whitespace-nowrap">{formatDate(reminder.due_date)}</p>
        </div>
      </div>
      <dl className="mt-3 space-y-1 border-t border-stone-200 pt-3 text-sm dark:border-stone-800">
        <Amount label="Ventes à déclarer" amount={formatCents(reminder.goods_revenue)} />
        <Amount label="Services à déclarer" amount={formatCents(reminder.services_revenue)} />
        <Amount
          label="Cotisations estimées sur les ventes"
          amount={formatCents(reminder.estimated_goods_contributions)}
        />
        <Amount label="Cotisations estimées sur les services" amount={services} />
      </dl>
      <p className="mt-3 text-xs text-stone-500">
        Estimation. Les dates et montants exacts sont ceux de ton espace URSSAF.
      </p>
    </div>
  )
}

/** Gain net par canal de vente sur l'année, avec le repère DAC7. */
export function Channels({ channels }: { channels: ChannelTotals[] }) {
  if (channels.length === 0) {
    return (
      <p className={`${cardClass} px-3 py-4 text-sm text-stone-600 dark:text-stone-400`}>
        Aucune vente cette année.{' '}
        <Link to="/stock" className="font-semibold underline">
          Voir le stock
        </Link>
      </p>
    )
  }
  return (
    <ul className={`${cardClass} divide-y divide-stone-200 dark:divide-stone-800`}>
      {channels.map((channel) => (
        <li key={channel.channel} className="flex items-center gap-3 px-3 py-2.5">
          <div className="min-w-0 flex-1">
            <p className="font-bold first-letter:uppercase">{channel.channel}</p>
            <p className="text-sm text-stone-600 tabular-nums dark:text-stone-400">
              {channel.sales_count} vente{channel.sales_count > 1 ? 's' : ''} ·{' '}
              {formatCents(channel.revenue)} encaissés
              {channel.dac7_alert && ' · seuil DAC7 atteint'}
            </p>
          </div>
          <span className="font-bold tabular-nums">{formatCents(channel.net)}</span>
        </li>
      ))}
    </ul>
  )
}
