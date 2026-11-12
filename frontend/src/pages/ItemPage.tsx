import { useState } from 'react'
import { Link, useLocation, useParams } from 'react-router'
import { useItem } from '../api/items'
import { Button, ErrorText, SectionTitle } from '../components/ui'
import { SaleCard } from '../features/sales/SaleCard'
import { SellForm } from '../features/sales/SellForm'
import { ItemSimulator } from '../features/simulator/ItemSimulator'
import { ExpensesSection } from '../features/stock/ExpensesSection'
import { CancelItem, ItemEditForm } from '../features/stock/ItemActions'
import { ItemDetails, ItemFigures, PurchaseInfo } from '../features/stock/ItemSummary'
import { PhotosSection } from '../features/stock/PhotosSection'
import { StatusSelect } from '../features/stock/StatusSelect'
import { formatDate } from '../lib/dates'
import { CATEGORY_LABELS, CONDITION_LABELS } from '../lib/labels'

export function ItemPage() {
  const id = Number(useParams().id)
  const item = useItem(id)
  const location = useLocation()
  const notice = (location.state as { notice?: string } | null)?.notice
  const [editing, setEditing] = useState(false)
  const [selling, setSelling] = useState(false)

  if (item.isPending) return <p className="text-stone-500">Chargement…</p>
  if (item.isError) {
    return (
      <div className="space-y-4">
        <ErrorText error={item.error} />
        <Link to="/stock" className="font-semibold underline">
          Retour au stock
        </Link>
      </div>
    )
  }

  const data = item.data
  const cancelled = data.cancelled_at !== null
  const activeSale = data.sales.find((sale) => sale.cancelled_at === null)
  const pastSales = data.sales.filter((sale) => sale.cancelled_at !== null).reverse()
  const sellable = !cancelled && data.status !== 'vendu'
  const subtitle = [
    `N° ${data.register_number}`,
    CATEGORY_LABELS[data.category],
    data.condition && CONDITION_LABELS[data.condition],
  ]
    .filter(Boolean)
    .join(' · ')

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <Link to="/stock" className="text-sm font-semibold text-stone-600 dark:text-stone-400">
          ← Stock
        </Link>
        <div className="mt-2 flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-3xl leading-tight font-extrabold tracking-tight">{data.title}</h1>
            <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">{subtitle}</p>
            {!cancelled && !editing && (
              <button
                type="button"
                onClick={() => setEditing(true)}
                className="mt-3 h-10 rounded-lg border border-stone-300 px-4 text-sm font-semibold hover:bg-stone-100 dark:border-stone-700 dark:hover:bg-stone-800"
              >
                Modifier
              </button>
            )}
          </div>
          {!cancelled && (
            <div className="shrink-0 pt-1">
              <StatusSelect itemId={data.id} status={data.status} />
            </div>
          )}
        </div>
      </div>

      {notice && (
        <p role="status" className="rounded-lg bg-amber-100 px-3 py-2 text-sm text-amber-950 dark:bg-amber-950 dark:text-amber-100">
          {notice}
        </p>
      )}
      {cancelled && data.cancelled_at && (
        <p className="rounded-lg bg-red-100 px-3 py-2 text-sm text-red-950 dark:bg-red-950 dark:text-red-100">
          <span className="font-bold">Pièce annulée le {formatDate(data.cancelled_at)}.</span>{' '}
          {data.cancellation_note}
        </p>
      )}

      {editing ? (
        <ItemEditForm item={data} onDone={() => setEditing(false)} />
      ) : (
        <>
          {sellable && !selling && (
            <Button className="w-full" onClick={() => setSelling(true)}>
              Vendre
            </Button>
          )}
          {sellable && selling && <SellForm item={data} onDone={() => setSelling(false)} />}
          {activeSale && <SaleCard sale={activeSale} />}
          <PhotosSection itemId={data.id} photos={data.photos} kind="piece" readOnly={cancelled} />
          <ItemFigures item={data} />
          <ExpensesSection
            itemId={data.id}
            expenses={data.expenses}
            total={data.expenses_total}
            readOnly={cancelled}
          />
          {sellable && !selling && <ItemSimulator item={data} />}
          <PurchaseInfo item={data} />
          <PhotosSection
            itemId={data.id}
            photos={data.photos}
            kind="justificatif"
            readOnly={cancelled}
          />
          <ItemDetails item={data} />
          {pastSales.length > 0 && (
            <section className="space-y-3">
              <SectionTitle>Historique des ventes</SectionTitle>
              {pastSales.map((sale) => (
                <SaleCard key={sale.id} sale={sale} />
              ))}
            </section>
          )}
          {sellable && (
            <div className="border-t border-stone-200 pt-6 dark:border-stone-800">
              <CancelItem item={data} />
            </div>
          )}
        </>
      )}
    </div>
  )
}
