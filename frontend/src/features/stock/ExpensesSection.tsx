import { useState, type FormEvent } from 'react'
import {
  useAddExpense,
  useDeleteExpense,
  type Expense,
  type ExpenseType,
} from '../../api/items'
import { cardClass, inputClass } from '../../components/styles'
import { Button, ErrorText, Field, SectionTitle } from '../../components/ui'
import { formatDate, todayIso } from '../../lib/dates'
import { EXPENSE_LABELS, options } from '../../lib/labels'
import { formatCents } from '../../lib/money'
import { MoneyInput } from './ItemForm'
import { requiredAmount } from './formState'

/**
 * Frais rattachés à une pièce (ils entrent dans son coût de revient), ou frais généraux
 * quand `itemId` est null (déduits du net du mois).
 */
export function ExpensesSection({
  itemId,
  expenses,
  total,
  readOnly = false,
}: {
  itemId: number | null
  expenses: Expense[]
  total?: number
  readOnly?: boolean
}) {
  const addExpense = useAddExpense(itemId)
  const deleteExpense = useDeleteExpense()
  const [open, setOpen] = useState(false)
  const [type, setType] = useState<ExpenseType>(itemId === null ? 'autre' : 'transport')
  const [amount, setAmount] = useState('')
  const [date, setDate] = useState(todayIso)
  const [note, setNote] = useState('')
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await addExpense.mutateAsync({
        type,
        amount: requiredAmount(amount, 'Montant'),
        date: date || todayIso(),
        note: note.trim() || null,
      })
      setAmount('')
      setNote('')
      setOpen(false)
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <section>
      <div className="flex items-baseline justify-between">
        <SectionTitle>{itemId === null ? 'Frais généraux' : 'Frais'}</SectionTitle>
        {total !== undefined && (
          <span className="text-sm font-semibold tabular-nums">{formatCents(total)}</span>
        )}
      </div>

      {expenses.length > 0 && (
        <ul className={`${cardClass} mt-3 divide-y divide-stone-200 dark:divide-stone-800`}>
          {expenses.map((expense) => (
            <li key={expense.id} className="flex items-center gap-3 px-3 py-2.5">
              <div className="min-w-0 flex-1">
                <p className="font-semibold">{EXPENSE_LABELS[expense.type]}</p>
                <p className="truncate text-sm text-stone-600 dark:text-stone-400">
                  {formatDate(expense.date)}
                  {expense.note && ` · ${expense.note}`}
                </p>
              </div>
              <span className="font-semibold tabular-nums">{formatCents(expense.amount)}</span>
              {!readOnly && (
                <button
                  type="button"
                  aria-label={`Supprimer le frais ${EXPENSE_LABELS[expense.type]}`}
                  disabled={deleteExpense.isPending}
                  onClick={() => {
                    if (window.confirm('Supprimer ce frais ?')) deleteExpense.mutate(expense.id)
                  }}
                  className="flex size-9 items-center justify-center rounded-lg text-stone-500 hover:bg-stone-100 dark:hover:bg-stone-800"
                >
                  ✕
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-2">
        <ErrorText error={deleteExpense.error} />
      </div>

      {!readOnly && !open && (
        <Button variant="secondary" className="mt-3 w-full" onClick={() => setOpen(true)}>
          Ajouter un frais
        </Button>
      )}
      {!readOnly && open && (
        <form onSubmit={submit} className={`${cardClass} mt-3 space-y-3 p-3`}>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Type">
              <select
                value={type}
                onChange={(event) => setType(event.target.value as ExpenseType)}
                className={inputClass}
              >
                {options(EXPENSE_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Montant">
              <MoneyInput value={amount} onChange={setAmount} required />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Date">
              <input
                type="date"
                value={date}
                onChange={(event) => setDate(event.target.value)}
                className={inputClass}
              />
            </Field>
            <Field label="Note">
              <input
                value={note}
                onChange={(event) => setNote(event.target.value)}
                className={inputClass}
              />
            </Field>
          </div>
          <ErrorText error={error} />
          <div className="flex gap-2">
            <Button type="submit" disabled={addExpense.isPending} className="flex-1">
              {addExpense.isPending ? 'Ajout…' : 'Ajouter'}
            </Button>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              Fermer
            </Button>
          </div>
        </form>
      )}
    </section>
  )
}
