import { useState } from 'react'
import { downloadSalesCsv, useGeneralExpenses, useSales } from '../api/sales'
import { inputClass } from '../components/styles'
import { Button, Chip, ErrorText, Field, SectionTitle } from '../components/ui'
import { MonthTotals } from '../features/sales/MonthTotals'
import { SalesTable } from '../features/sales/SalesTable'
import { ExpensesSection } from '../features/stock/ExpensesSection'

export function SalesPage() {
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [channel, setChannel] = useState<string>()
  const filters = { from, to, channel }
  const sales = useSales(filters)
  // Liste des canaux : tirée de toutes les ventes, pas seulement de celles affichées.
  const allSales = useSales({})
  const generalExpenses = useGeneralExpenses()
  const [exportError, setExportError] = useState<unknown>(null)
  const [exporting, setExporting] = useState(false)

  const channels = [...new Set((allSales.data?.sales ?? []).map((sale) => sale.channel))].sort()
  const count = sales.data?.sales.length ?? 0
  const filtered = Boolean(from || to || channel)

  async function exportCsv() {
    setExportError(null)
    setExporting(true)
    try {
      await downloadSalesCsv(filters)
    } catch (caught) {
      setExportError(caught)
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">Ventes</h1>
          <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
            {sales.isPending ? 'Chargement…' : `${count} vente${count > 1 ? 's' : ''}`}
          </p>
        </div>
        <Button
          variant="secondary"
          className="h-10 text-sm"
          disabled={exporting || count === 0}
          onClick={exportCsv}
        >
          {exporting ? 'Export…' : 'Exporter en CSV'}
        </Button>
      </div>
      <ErrorText error={exportError ?? sales.error} />

      <div className="space-y-3">
        <div className="grid grid-cols-2 gap-3 sm:max-w-md">
          <Field label="Du">
            <input
              type="date"
              value={from}
              onChange={(event) => setFrom(event.target.value)}
              className={inputClass}
            />
          </Field>
          <Field label="Au">
            <input
              type="date"
              value={to}
              onChange={(event) => setTo(event.target.value)}
              className={inputClass}
            />
          </Field>
        </div>
        {channels.length > 0 && (
          <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1">
            <Chip active={!channel} onClick={() => setChannel(undefined)}>
              Tous les canaux
            </Chip>
            {channels.map((name) => (
              <Chip key={name} active={channel === name} onClick={() => setChannel(name)}>
                <span className="inline-block first-letter:uppercase">{name}</span>
              </Chip>
            ))}
          </div>
        )}
      </div>

      {sales.data && sales.data.months.length > 0 && (
        <section className="space-y-3">
          <SectionTitle>Totaux par mois</SectionTitle>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {sales.data.months.map((totals) => (
              <MonthTotals key={totals.month} totals={totals} />
            ))}
          </div>
        </section>
      )}

      <section className="space-y-3">
        <SectionTitle>Ventes</SectionTitle>
        {sales.data && count === 0 && (
          <p className="rounded-xl border border-dashed border-stone-300 px-4 py-10 text-center font-semibold dark:border-stone-700">
            {filtered
              ? 'Aucune vente ne correspond.'
              : 'Aucune vente pour l\'instant. Ouvre une pièce du stock et touche « Vendre ».'}
          </p>
        )}
        {sales.data && count > 0 && <SalesTable sales={sales.data.sales} />}
      </section>

      <div className="sm:max-w-xl">
        <ExpensesSection itemId={null} expenses={generalExpenses.data ?? []} />
        <p className="mt-2 text-sm text-stone-600 dark:text-stone-400">
          Abonnements, emballages, essence… Ils ne sont rattachés à aucune pièce et sont déduits du
          net du mois.
        </p>
      </div>
    </div>
  )
}
