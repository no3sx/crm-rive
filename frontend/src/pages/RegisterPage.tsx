import { useState } from 'react'
import { Link } from 'react-router'
import { downloadRegister, useRegister, type RegisterRow } from '../api/register'
import { cardClass, inputClass } from '../components/styles'
import { Button, Chip, ErrorText, Field } from '../components/ui'
import { formatDate } from '../lib/dates'
import { formatCents } from '../lib/money'

function Row({ row }: { row: RegisterRow }) {
  const cancelled = row.cancelled_at !== null
  const seller = [row.seller_name, row.seller_phone].filter(Boolean).join(' · ')
  return (
    <li className={cancelled ? 'opacity-60' : ''}>
      <Link to={`/stock/${row.item_id}`} className="flex gap-3 px-3 py-2.5">
        <span className="w-8 shrink-0 pt-0.5 text-sm font-bold text-stone-500 tabular-nums">
          {row.register_number}
        </span>
        <div className="min-w-0 flex-1">
          <p className={`font-semibold ${cancelled ? 'line-through' : ''}`}>{row.description}</p>
          <p className="text-sm text-stone-600 dark:text-stone-400">
            {formatDate(row.purchase_date)}
            {row.purchase_payment_method && ` · ${row.purchase_payment_method}`}
            {row.lot_label && ` · ${row.lot_label}`}
            {row.proofs_count > 0 &&
              ` · ${row.proofs_count} justificatif${row.proofs_count > 1 ? 's' : ''}`}
          </p>
          {seller && <p className="text-sm">{seller}</p>}
          {row.purchase_address && (
            <p className="text-sm text-stone-600 dark:text-stone-400">{row.purchase_address}</p>
          )}
          {cancelled && (
            <p className="text-sm font-semibold">
              Annulée{row.cancellation_note && ` : ${row.cancellation_note}`}
            </p>
          )}
          {!cancelled && row.incomplete && (
            <p className="text-sm font-semibold text-amber-700 dark:text-amber-400">
              <span aria-hidden="true">● </span>Registre incomplet : ni vendeur, ni lieu d'achat
            </p>
          )}
        </div>
        <span className="font-semibold tabular-nums">{formatCents(row.purchase_price)}</span>
      </Link>
    </li>
  )
}

export function RegisterPage() {
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [onlyIncomplete, setOnlyIncomplete] = useState(false)
  const filters = { from, to }
  const register = useRegister(filters)
  const [exporting, setExporting] = useState<'pdf' | 'csv' | null>(null)
  const [exportError, setExportError] = useState<unknown>(null)

  const rows = register.data?.rows ?? []
  const incomplete = rows.filter((row) => row.incomplete && row.cancelled_at === null)
  const shown = onlyIncomplete ? incomplete : rows

  async function exportAs(format: 'pdf' | 'csv') {
    setExportError(null)
    setExporting(format)
    try {
      await downloadRegister(format, filters)
    } catch (caught) {
      setExportError(caught)
    } finally {
      setExporting(null)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">Registre</h1>
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
          Une ligne par pièce achetée, dans l'ordre de saisie. Une pièce annulée garde sa ligne et
          son numéro.
        </p>
      </div>

      <div className="flex gap-2">
        <Button
          className="flex-1"
          disabled={exporting !== null || rows.length === 0}
          onClick={() => exportAs('pdf')}
        >
          {exporting === 'pdf' ? 'Export…' : 'Exporter en PDF'}
        </Button>
        <Button
          variant="secondary"
          disabled={exporting !== null || rows.length === 0}
          onClick={() => exportAs('csv')}
        >
          {exporting === 'csv' ? 'Export…' : 'CSV'}
        </Button>
      </div>
      <ErrorText error={exportError ?? register.error} />
      {register.data && !register.data.business_name && (
        <p className="text-sm text-stone-600 dark:text-stone-400">
          Ajoute le nom et le SIRET de ton entreprise dans les{' '}
          <Link to="/reglages" className="font-semibold underline">
            réglages
          </Link>{' '}
          pour qu'ils figurent en tête du PDF.
        </p>
      )}

      <div className="grid grid-cols-2 gap-3 sm:max-w-md">
        <Field label="Achats du">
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
      {incomplete.length > 0 && (
        <div className="flex gap-2">
          <Chip active={!onlyIncomplete} onClick={() => setOnlyIncomplete(false)}>
            Toutes ({rows.length})
          </Chip>
          <Chip active={onlyIncomplete} onClick={() => setOnlyIncomplete(true)}>
            Incomplètes ({incomplete.length})
          </Chip>
        </div>
      )}

      {register.isPending && <p className="text-stone-500">Chargement…</p>}
      {register.data && shown.length === 0 && (
        <p className="rounded-xl border border-dashed border-stone-300 px-4 py-10 text-center font-semibold dark:border-stone-700">
          Aucune ligne sur cette période.
        </p>
      )}
      {shown.length > 0 && (
        <ul className={`${cardClass} divide-y divide-stone-200 dark:divide-stone-800`}>
          {shown.map((row) => (
            <Row key={row.register_number} row={row} />
          ))}
        </ul>
      )}
    </div>
  )
}
