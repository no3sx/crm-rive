import type { ReactNode } from 'react'
import { useCancelSale, type Sale } from '../../api/sales'
import { cardClass } from '../../components/styles'
import { Button, ErrorText } from '../../components/ui'
import { formatDate } from '../../lib/dates'
import { formatBasisPoints, formatCents } from '../../lib/money'

function Line({ label, amount, strong }: { label: ReactNode; amount: number; strong?: boolean }) {
  return (
    <div className={`flex justify-between gap-3 px-3 py-2 ${strong ? 'font-bold' : ''}`}>
      <span className={strong ? '' : 'text-stone-600 dark:text-stone-400'}>{label}</span>
      <span className="tabular-nums">{formatCents(amount)}</span>
    </div>
  )
}

/** Détail d'une vente : du prix encaissé au net, avec les taux figés ce jour-là. */
export function SaleCard({ sale }: { sale: Sale }) {
  const cancel = useCancelSale()
  const cancelled = sale.cancelled_at !== null
  const facts = [
    sale.net_margin_bp !== null && `Marge nette ${formatBasisPoints(sale.net_margin_bp)}`,
    sale.yield_bp !== null && `Rendement ${formatBasisPoints(sale.yield_bp)}`,
    sale.days_in_stock !== null && `${sale.days_in_stock} j en stock`,
  ].filter(Boolean)

  return (
    <div className={`${cardClass} ${cancelled ? 'opacity-60' : ''}`}>
      <div className="flex items-start justify-between gap-3 p-3">
        <div>
          <p className="font-bold first-letter:uppercase">
            {cancelled ? 'Vente annulée' : 'Vendu'} · {sale.channel}
          </p>
          <p className="text-sm text-stone-600 dark:text-stone-400">
            {formatDate(sale.sale_date)}
            {sale.buyer_name && ` · ${sale.buyer_name}`}
            {sale.payment_method && ` · ${sale.payment_method}`}
          </p>
          {cancelled && sale.cancellation_note && (
            <p className="mt-1 text-sm">Motif : {sale.cancellation_note}</p>
          )}
        </div>
        <div className="text-right">
          <p className="text-xs font-bold tracking-widest text-stone-500 uppercase">Net</p>
          <p className={`text-2xl font-extrabold tabular-nums ${cancelled ? 'line-through' : ''}`}>
            {formatCents(sale.net)}
          </p>
          {!sale.income_tax_included && (
            <p className="text-xs text-stone-500">hors impôt sur le revenu</p>
          )}
        </div>
      </div>
      <div className="divide-y divide-stone-200 border-t border-stone-200 text-sm dark:divide-stone-800 dark:border-stone-800">
        <Line label="Prix de vente" amount={sale.sale_price} />
        {sale.shipping_charged > 0 && <Line label="+ Port facturé" amount={sale.shipping_charged} />}
        <Line
          label={`− Cotisations sociales (${formatBasisPoints(sale.rate_social_bp)})`}
          amount={sale.levies.social}
        />
        {sale.income_tax_included && (
          <Line
            label={`− Impôt, versement libératoire (${formatBasisPoints(sale.rate_income_tax_bp)})`}
            amount={sale.levies.income_tax}
          />
        )}
        <Line
          label={`− Formation (${formatBasisPoints(sale.rate_training_bp)})`}
          amount={sale.levies.training}
        />
        <Line label="− Coût de revient" amount={sale.cost_price} />
        {sale.platform_fees > 0 && <Line label="− Commission" amount={sale.platform_fees} />}
        {sale.shipping_cost > 0 && <Line label="− Port payé" amount={sale.shipping_cost} />}
        <Line label="= Net" amount={sale.net} strong />
      </div>
      {facts.length > 0 && (
        <p className="border-t border-stone-200 px-3 py-2 text-sm text-stone-600 dark:border-stone-800 dark:text-stone-400">
          {facts.join(' · ')}
        </p>
      )}
      {!cancelled && (
        <div className="space-y-2 border-t border-stone-200 p-3 dark:border-stone-800">
          <ErrorText error={cancel.error} />
          <Button
            variant="danger"
            className="w-full"
            disabled={cancel.isPending}
            onClick={() => {
              const note = window.prompt(
                'Annuler cette vente ? Elle sort du chiffre d\'affaires et la pièce repasse « en vente ».\n\nMotif (facultatif) :',
              )
              if (note !== null) cancel.mutate({ saleId: sale.id, note: note.trim() || null })
            }}
          >
            {cancel.isPending ? 'Annulation…' : 'Annuler la vente'}
          </Button>
        </div>
      )}
    </div>
  )
}
