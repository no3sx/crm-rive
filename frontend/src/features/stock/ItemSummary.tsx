import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { ItemDetail } from '../../api/items'
import { cardClass } from '../../components/styles'
import { SectionTitle } from '../../components/ui'
import { formatDate } from '../../lib/dates'
import { formatCents } from '../../lib/money'

function Figure({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className={`${cardClass} p-3`}>
      <p className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
        {label}
      </p>
      <p className={`mt-1 tabular-nums ${strong ? 'text-2xl font-extrabold' : 'text-xl font-bold'}`}>
        {value}
      </p>
    </div>
  )
}

/** Chiffres clés : ce que la pièce a coûté et depuis quand elle est en stock. */
export function ItemFigures({ item }: { item: ItemDetail }) {
  return (
    <section className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <Figure label="Coût de revient" value={formatCents(item.cost_price)} strong />
      <Figure label="Prix d'achat" value={formatCents(item.purchase_price)} />
      <Figure label="Frais" value={formatCents(item.expenses_total)} />
      <Figure label="En stock" value={`${item.days_in_stock} j`} />
      {item.listed_price !== null && (
        <Figure label="Prix affiché" value={formatCents(item.listed_price)} />
      )}
      {item.target_price !== null && (
        <Figure label="Prix cible" value={formatCents(item.target_price)} />
      )}
    </section>
  )
}

function Row({ label, children }: { label: string; children: ReactNode }) {
  if (children === null || children === undefined || children === '') return null
  return (
    <div className="flex gap-4 px-3 py-2.5">
      <dt className="w-28 shrink-0 text-sm text-stone-600 dark:text-stone-400">{label}</dt>
      <dd className="min-w-0 flex-1 font-medium whitespace-pre-line">{children}</dd>
    </div>
  )
}

const listClass = `${cardClass} mt-3 divide-y divide-stone-200 dark:divide-stone-800`

/** Achat et vendeur : les informations qui alimentent le registre. */
export function PurchaseInfo({ item }: { item: ItemDetail }) {
  return (
    <section>
      <SectionTitle>Achat</SectionTitle>
      <dl className={listClass}>
        <Row label="N° de registre">{item.register_number}</Row>
        <Row label="Date">{formatDate(item.purchase_date)}</Row>
        <Row label="Lieu d'achat">{item.purchase_address}</Row>
        <Row label="Vendeur">{item.seller_name}</Row>
        <Row label="Téléphone">
          {item.seller_phone && (
            <a href={`tel:${item.seller_phone.replace(/\s/g, '')}`} className="underline">
              {item.seller_phone}
            </a>
          )}
        </Row>
        <Row label="Canal">{item.purchase_channel}</Row>
        <Row label="Paiement">{item.purchase_payment_method}</Row>
        {item.lot && (
          <Row label="Lot">
            <Link to={`/lots/${item.lot.id}`} className="underline">
              {item.lot.label ?? `Lot n° ${item.lot.id}`}
            </Link>
            {` · ${formatCents(item.lot.total_price)} pour ${item.lot.items.length} pièces`}
          </Row>
        )}
      </dl>
    </section>
  )
}

export function ItemDetails({ item }: { item: ItemDetail }) {
  const empty =
    !item.brand && !item.model && !item.location && !item.description && !item.notes && !item.listed_at
  if (empty) return null
  return (
    <section>
      <SectionTitle>Détails</SectionTitle>
      <dl className={listClass}>
        <Row label="Marque">{item.brand}</Row>
        <Row label="Modèle">{item.model}</Row>
        <Row label="Emplacement">{item.location}</Row>
        <Row label="En vente depuis">{item.listed_at && formatDate(item.listed_at)}</Row>
        <Row label="Description">{item.description}</Row>
        <Row label="Notes">{item.notes}</Row>
      </dl>
    </section>
  )
}
