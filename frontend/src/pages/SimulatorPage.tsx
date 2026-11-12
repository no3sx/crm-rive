import { useDeferredValue, useState } from 'react'
import { Link } from 'react-router'
import { useModelStats } from '../api/priceReferences'
import { useSimulation } from '../api/simulate'
import { inputClass } from '../components/styles'
import { ErrorText, Field, SectionTitle } from '../components/ui'
import { SimulationResult } from '../features/simulator/SimulationResult'
import { MoneyInput } from '../features/stock/ItemForm'
import { Suggestions } from '../features/stock/PurchaseFields'
import { centsToInput, formatCents, parseEuros } from '../lib/money'

const optional = (value: string) => (value.trim() ? parseEuros(value) : 0)

/** Simulateur avant achat : vaut-il le coup d'acheter à ce prix ? */
export function SimulatorPage() {
  const stats = useModelStats()
  const [form, setForm] = useState({
    brand: '',
    model: '',
    purchase: '',
    expenses: '',
    resale: '',
    fees: '',
    shipping: '',
  })
  const input = useDeferredValue(form)
  const change = (patch: Partial<typeof form>) => setForm({ ...form, ...patch })

  const purchase = input.purchase.trim() ? parseEuros(input.purchase) : null
  const resale = input.resale.trim() ? parseEuros(input.resale) : null
  const expenses = optional(input.expenses)
  const fees = optional(input.fees)
  const shipping = optional(input.shipping)
  const valid =
    purchase !== null && resale !== null && expenses !== null && fees !== null && shipping !== null
  const simulation = useSimulation(
    valid
      ? {
          purchase_price: purchase,
          estimated_expenses: expenses,
          resale_price: resale,
          platform_fees: fees,
          shipping_cost: shipping,
          brand: input.brand.trim() || undefined,
          model: input.model.trim() || undefined,
        }
      : null,
  )

  const known = stats.data?.find(
    (entry) =>
      entry.brand.toLowerCase() === form.brand.trim().toLowerCase() &&
      entry.model.toLowerCase() === form.model.trim().toLowerCase(),
  )

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight">Simulateur</h1>
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
          Avant d'acheter : le net que tu peux espérer, et le prix d'achat à ne pas dépasser.
        </p>
      </div>

      <section className="space-y-3">
        <SectionTitle>Modèle</SectionTitle>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Marque" hint="facultatif">
            <input
              list="reference-brands"
              value={form.brand}
              onChange={(event) => change({ brand: event.target.value })}
              className={inputClass}
            />
            <Suggestions
              id="reference-brands"
              values={[...new Set((stats.data ?? []).map((entry) => entry.brand))]}
            />
          </Field>
          <Field label="Modèle" hint="facultatif">
            <input
              list="reference-models"
              value={form.model}
              onChange={(event) => change({ model: event.target.value })}
              className={inputClass}
            />
            <Suggestions
              id="reference-models"
              values={(stats.data ?? [])
                .filter(
                  (entry) =>
                    !form.brand.trim() ||
                    entry.brand.toLowerCase() === form.brand.trim().toLowerCase(),
                )
                .map((entry) => entry.model)}
            />
          </Field>
        </div>
        {known && !form.resale && (
          <button
            type="button"
            onClick={() => change({ resale: centsToInput(known.median) })}
            className="text-sm font-semibold underline"
          >
            Reprendre la médiane du marché ({formatCents(known.median)}) comme prix de revente
          </button>
        )}
      </section>

      <section className="space-y-3">
        <SectionTitle>Chiffres</SectionTitle>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Prix d'achat">
            <MoneyInput value={form.purchase} onChange={(purchase) => change({ purchase })} />
          </Field>
          <Field label="Frais estimés" hint="transport…">
            <MoneyInput value={form.expenses} onChange={(expenses) => change({ expenses })} />
          </Field>
        </div>
        <Field label="Prix de revente visé">
          <MoneyInput value={form.resale} onChange={(resale) => change({ resale })} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Commission">
            <MoneyInput value={form.fees} onChange={(fees) => change({ fees })} />
          </Field>
          <Field label="Port payé">
            <MoneyInput value={form.shipping} onChange={(shipping) => change({ shipping })} />
          </Field>
        </div>
      </section>

      <ErrorText error={simulation.error} />
      {!valid && (
        <p className="text-sm text-stone-600 dark:text-stone-400">
          Indique au moins le prix d'achat et le prix de revente.
        </p>
      )}
      {valid && simulation.data && (
        <SimulationResult
          result={simulation.data}
          showMaxPurchase
          stale={simulation.isPlaceholderData}
        />
      )}
      <Link to="/prix" className="block text-sm font-semibold underline">
        Prix de référence du marché
      </Link>
    </div>
  )
}
