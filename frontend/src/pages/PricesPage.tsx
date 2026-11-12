import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  useAddReference,
  useDeleteReference,
  useModelStats,
  useReferences,
  type ModelStats,
} from '../api/priceReferences'
import type { ItemCondition } from '../api/items'
import { cardClass, inputClass } from '../components/styles'
import { Button, ErrorText, Field, SectionTitle } from '../components/ui'
import { MoneyInput } from '../features/stock/ItemForm'
import { requiredAmount } from '../features/stock/formState'
import { Suggestions } from '../features/stock/PurchaseFields'
import { formatDate, todayIso } from '../lib/dates'
import { CONDITION_LABELS, options } from '../lib/labels'
import { formatCents } from '../lib/money'

function Observations({ stats }: { stats: ModelStats }) {
  const references = useReferences(stats.brand, stats.model, true)
  const remove = useDeleteReference()
  return (
    <ul className="divide-y divide-stone-200 border-t border-stone-200 text-sm dark:divide-stone-800 dark:border-stone-800">
      {references.data?.map((reference) => (
        <li key={reference.id} className="flex items-center gap-3 px-3 py-2">
          <div className="min-w-0 flex-1">
            <p className="font-semibold tabular-nums">
              {formatCents(reference.price)}
              <span className="font-normal text-stone-600 dark:text-stone-400">
                {reference.is_sold_price ? ' · vendu' : ' · annonce'}
              </span>
            </p>
            <p className="truncate text-stone-600 dark:text-stone-400">
              {[
                formatDate(reference.observed_at),
                reference.source,
                reference.variant,
                reference.condition && CONDITION_LABELS[reference.condition],
              ]
                .filter(Boolean)
                .join(' · ')}
            </p>
          </div>
          <button
            type="button"
            aria-label="Supprimer ce relevé"
            disabled={remove.isPending}
            onClick={() => {
              if (window.confirm('Supprimer ce relevé ?')) remove.mutate(reference.id)
            }}
            className="flex size-9 items-center justify-center rounded-lg text-stone-500 hover:bg-stone-100 dark:hover:bg-stone-800"
          >
            ✕
          </button>
        </li>
      ))}
    </ul>
  )
}

function ModelCard({ stats }: { stats: ModelStats }) {
  const [open, setOpen] = useState(false)
  return (
    <li className={cardClass}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex w-full items-start justify-between gap-3 p-3 text-left"
      >
        <div className="min-w-0">
          <p className="font-bold">
            {stats.brand} {stats.model}
          </p>
          <p className="text-sm text-stone-600 tabular-nums dark:text-stone-400">
            {formatCents(stats.min)} à {formatCents(stats.max)} · {stats.count} relevé
            {stats.count > 1 ? 's' : ''}
            {stats.sold_count > 0 && ` dont ${stats.sold_count} vendu${stats.sold_count > 1 ? 's' : ''}`}
          </p>
        </div>
        <div className="text-right">
          <p className="text-xs font-bold tracking-widest text-stone-500 uppercase">Médiane</p>
          <p className="text-xl font-extrabold tabular-nums">{formatCents(stats.median)}</p>
        </div>
      </button>
      {open && <Observations stats={stats} />}
    </li>
  )
}

const emptyForm = () => ({
  brand: '',
  model: '',
  variant: '',
  condition: '' as ItemCondition | '',
  price: '',
  source: '',
  observed_at: todayIso(),
  is_sold_price: false,
})

export function PricesPage() {
  const stats = useModelStats()
  const add = useAddReference()
  const [form, setForm] = useState(emptyForm)
  const [error, setError] = useState<unknown>(null)
  const change = (patch: Partial<typeof form>) => setForm({ ...form, ...patch })

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await add.mutateAsync({
        brand: form.brand.trim(),
        model: form.model.trim(),
        variant: form.variant.trim() || null,
        condition: form.condition || null,
        price: requiredAmount(form.price, 'Prix'),
        source: form.source.trim() || null,
        observed_at: form.observed_at || todayIso(),
        is_sold_price: form.is_sold_price,
      })
      // On garde la marque et le modèle : on relève souvent plusieurs prix d'affilée.
      setForm({ ...emptyForm(), brand: form.brand, model: form.model })
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <Link to="/simulateur" className="text-sm font-semibold text-stone-600 dark:text-stone-400">
          ← Simulateur
        </Link>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight">Prix de référence</h1>
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
          Les prix relevés sur le marché, par modèle. Les ventes constatées valent mieux que les
          annonces.
        </p>
      </div>

      <form onSubmit={submit} className={`${cardClass} space-y-3 p-3`}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Marque">
            <input
              list="price-brands"
              value={form.brand}
              onChange={(event) => change({ brand: event.target.value })}
              required
              className={inputClass}
            />
            <Suggestions
              id="price-brands"
              values={[...new Set((stats.data ?? []).map((entry) => entry.brand))]}
            />
          </Field>
          <Field label="Modèle">
            <input
              list="price-models"
              value={form.model}
              onChange={(event) => change({ model: event.target.value })}
              required
              className={inputClass}
            />
            <Suggestions id="price-models" values={(stats.data ?? []).map((entry) => entry.model)} />
          </Field>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Prix">
            <MoneyInput value={form.price} onChange={(price) => change({ price })} required />
          </Field>
          <Field label="Relevé le">
            <input
              type="date"
              value={form.observed_at}
              onChange={(event) => change({ observed_at: event.target.value })}
              className={inputClass}
            />
          </Field>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Source" hint="facultatif">
            <input
              value={form.source}
              onChange={(event) => change({ source: event.target.value })}
              placeholder="leboncoin, Selency…"
              className={inputClass}
            />
          </Field>
          <Field label="État" hint="facultatif">
            <select
              value={form.condition}
              onChange={(event) => change({ condition: event.target.value as ItemCondition | '' })}
              className={inputClass}
            >
              <option value="">—</option>
              {options(CONDITION_LABELS).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <Field label="Variante" hint="facultatif">
          <input
            value={form.variant}
            onChange={(event) => change({ variant: event.target.value })}
            placeholder="1 place, cuir…"
            className={inputClass}
          />
        </Field>
        <label className="flex cursor-pointer items-center gap-3 py-1">
          <input
            type="checkbox"
            checked={form.is_sold_price}
            onChange={(event) => change({ is_sold_price: event.target.checked })}
            className="size-5 accent-stone-900 dark:accent-stone-100"
          />
          <span className="font-semibold">Prix de vente constaté (pas seulement une annonce)</span>
        </label>
        <ErrorText error={error} />
        <Button type="submit" disabled={add.isPending} className="w-full">
          {add.isPending ? 'Ajout…' : 'Ajouter le relevé'}
        </Button>
      </form>

      <section className="space-y-3">
        <SectionTitle>Par modèle</SectionTitle>
        <ErrorText error={stats.error} />
        {stats.data?.length === 0 && (
          <p className="text-sm text-stone-600 dark:text-stone-400">Aucun relevé pour l'instant.</p>
        )}
        <ul className="space-y-3">
          {stats.data?.map((entry) => (
            <ModelCard key={`${entry.brand}|${entry.model}`} stats={entry} />
          ))}
        </ul>
      </section>
    </div>
  )
}
