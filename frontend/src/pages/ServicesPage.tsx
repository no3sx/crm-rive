import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  useAddOtherRevenue,
  useDeleteOtherRevenue,
  useOtherRevenues,
  type ActivityType,
} from '../api/otherRevenues'
import { cardClass, inputClass } from '../components/styles'
import { Button, ErrorText, Field, SectionTitle } from '../components/ui'
import { requiredAmount } from '../features/stock/formState'
import { MoneyInput } from '../features/stock/ItemForm'
import { formatDate, todayIso } from '../lib/dates'
import { formatCents } from '../lib/money'

const ACTIVITY_LABELS: Record<ActivityType, string> = {
  services_bnc: 'Prestation BNC',
  services_bic: 'Prestation BIC',
}

/** Chiffre d'affaires hors revente (développement…) : il compte dans les seuils et l'URSSAF. */
export function ServicesPage() {
  const revenues = useOtherRevenues()
  const add = useAddOtherRevenue()
  const remove = useDeleteOtherRevenue()
  const [amount, setAmount] = useState('')
  const [date, setDate] = useState(todayIso)
  const [type, setType] = useState<ActivityType>('services_bnc')
  const [label, setLabel] = useState('')
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await add.mutateAsync({
        amount: requiredAmount(amount, 'Montant encaissé'),
        date: date || todayIso(),
        activity_type: type,
        label: label.trim() || null,
      })
      setAmount('')
      setLabel('')
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <Link to="/" className="text-sm font-semibold text-stone-600 dark:text-stone-400">
          ← Tableau de bord
        </Link>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight">Prestations</h1>
        <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
          Ton chiffre d'affaires hors revente. Il compte dans les seuils de TVA, les plafonds micro
          et la déclaration URSSAF ; aucun net n'est calculé dessus.
        </p>
      </div>

      <form onSubmit={submit} className={`${cardClass} space-y-3 p-3`}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Montant encaissé">
            <MoneyInput value={amount} onChange={setAmount} required />
          </Field>
          <Field label="Date d'encaissement">
            <input
              type="date"
              value={date}
              onChange={(event) => setDate(event.target.value)}
              className={inputClass}
            />
          </Field>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Type">
            <select
              value={type}
              onChange={(event) => setType(event.target.value as ActivityType)}
              className={inputClass}
            >
              <option value="services_bnc">BNC (libéral)</option>
              <option value="services_bic">BIC (commercial)</option>
            </select>
          </Field>
          <Field label="Libellé" hint="facultatif">
            <input
              value={label}
              onChange={(event) => setLabel(event.target.value)}
              className={inputClass}
            />
          </Field>
        </div>
        <ErrorText error={error} />
        <Button type="submit" disabled={add.isPending} className="w-full">
          {add.isPending ? 'Ajout…' : 'Ajouter la prestation'}
        </Button>
      </form>

      <section className="space-y-3">
        <SectionTitle>Prestations saisies</SectionTitle>
        <ErrorText error={revenues.error ?? remove.error} />
        {revenues.data?.length === 0 && (
          <p className="text-sm text-stone-600 dark:text-stone-400">Aucune prestation saisie.</p>
        )}
        {revenues.data && revenues.data.length > 0 && (
          <ul className={`${cardClass} divide-y divide-stone-200 dark:divide-stone-800`}>
            {revenues.data.map((revenue) => (
              <li key={revenue.id} className="flex items-center gap-3 px-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">
                    {revenue.label ?? ACTIVITY_LABELS[revenue.activity_type]}
                  </p>
                  <p className="text-sm text-stone-600 dark:text-stone-400">
                    {formatDate(revenue.date)} · {ACTIVITY_LABELS[revenue.activity_type]}
                  </p>
                </div>
                <span className="font-semibold tabular-nums">{formatCents(revenue.amount)}</span>
                <button
                  type="button"
                  aria-label="Supprimer cette prestation"
                  disabled={remove.isPending}
                  onClick={() => {
                    if (window.confirm('Supprimer cette prestation ?')) remove.mutate(revenue.id)
                  }}
                  className="flex size-9 items-center justify-center rounded-lg text-stone-500 hover:bg-stone-100 dark:hover:bg-stone-800"
                >
                  ✕
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
