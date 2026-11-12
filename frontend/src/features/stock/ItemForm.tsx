import type { ReactNode } from 'react'
import type { ItemCategory, ItemCondition } from '../../api/items'
import { inputClass, textareaClass } from '../../components/styles'
import { Chip, Field } from '../../components/ui'
import { CATEGORY_LABELS, CONDITION_LABELS, options } from '../../lib/labels'
import type { ItemFormState } from './formState'
import { PurchaseDetailFields, SellerFields, Suggestions } from './PurchaseFields'

const LOCATIONS = ['Cellier', 'Appartement', 'Tapissier', 'Horloger']

export function MoneyInput({
  value,
  onChange,
  disabled,
  required,
}: {
  value: string
  onChange: (value: string) => void
  disabled?: boolean
  required?: boolean
}) {
  return (
    <div className="relative">
      <input
        inputMode="decimal"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        required={required}
        autoComplete="off"
        className={`${inputClass} pr-9 tabular-nums disabled:opacity-60`}
      />
      <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-stone-500">
        €
      </span>
    </div>
  )
}

/**
 * Champs d'une pièce. En ajout rapide, l'essentiel est visible et le reste replié ;
 * en modification, tout est déplié.
 */
export function ItemForm({
  state,
  onChange,
  mode,
  priceLocked = false,
  photos,
}: {
  state: ItemFormState
  onChange: (patch: Partial<ItemFormState>) => void
  mode: 'create' | 'edit'
  /** Pièce d'un lot : le prix se règle depuis le lot. */
  priceLocked?: boolean
  photos?: ReactNode
}) {
  return (
    <div className="space-y-4">
      {photos}
      <Field label="Modèle / désignation">
        <input
          value={state.title}
          onChange={(event) => onChange({ title: event.target.value })}
          placeholder="Togo 1 place Marsala"
          required
          autoComplete="off"
          className={inputClass}
        />
      </Field>
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4">
        {options(CATEGORY_LABELS).map(([value, label]) => (
          <Chip
            key={value}
            active={state.category === value}
            onClick={() => onChange({ category: value as ItemCategory })}
          >
            {label}
          </Chip>
        ))}
      </div>
      <Field label="Prix d'achat" hint={priceLocked ? 'réglé depuis le lot' : undefined}>
        <MoneyInput
          value={state.purchase_price}
          onChange={(value) => onChange({ purchase_price: value })}
          disabled={priceLocked}
          required
        />
      </Field>
      <SellerFields state={state} onChange={onChange} />

      <details open={mode === 'edit'} className="group">
        <summary className="flex h-12 cursor-pointer list-none items-center justify-between rounded-lg border border-stone-300 px-3 font-semibold dark:border-stone-700 [&::-webkit-details-marker]:hidden">
          Plus de détails
          <span className="text-stone-500 group-open:rotate-180">▾</span>
        </summary>
        <div className="mt-4 space-y-4">
          <PurchaseDetailFields state={state} onChange={onChange} />
          <div className="grid grid-cols-2 gap-3">
            <Field label="Marque">
              <input
                value={state.brand}
                onChange={(event) => onChange({ brand: event.target.value })}
                placeholder="Ligne Roset"
                className={inputClass}
              />
            </Field>
            <Field label="Modèle">
              <input
                value={state.model}
                onChange={(event) => onChange({ model: event.target.value })}
                placeholder="Togo"
                className={inputClass}
              />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="État">
              <select
                value={state.condition}
                onChange={(event) =>
                  onChange({ condition: event.target.value as ItemCondition | '' })
                }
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
            <Field label="Emplacement">
              <input
                list="locations"
                value={state.location}
                onChange={(event) => onChange({ location: event.target.value })}
                className={inputClass}
              />
              <Suggestions id="locations" values={LOCATIONS} />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Prix cible">
              <MoneyInput
                value={state.target_price}
                onChange={(value) => onChange({ target_price: value })}
              />
            </Field>
            <Field label="Prix affiché">
              <MoneyInput
                value={state.listed_price}
                onChange={(value) => onChange({ listed_price: value })}
              />
            </Field>
          </div>
          {mode === 'edit' && (
            <Field label="Mise en vente le">
              <input
                type="date"
                value={state.listed_at}
                onChange={(event) => onChange({ listed_at: event.target.value })}
                className={inputClass}
              />
            </Field>
          )}
          <Field label="Description">
            <textarea
              value={state.description}
              onChange={(event) => onChange({ description: event.target.value })}
              className={textareaClass}
            />
          </Field>
          <Field label="Notes">
            <textarea
              value={state.notes}
              onChange={(event) => onChange({ notes: event.target.value })}
              className={textareaClass}
            />
          </Field>
        </div>
      </details>
    </div>
  )
}
