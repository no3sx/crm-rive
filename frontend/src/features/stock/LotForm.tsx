import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router'
import type { ItemCategory } from '../../api/items'
import { useCreateLot } from '../../api/lots'
import { inputClass } from '../../components/styles'
import { Button, ErrorText, Field, SectionTitle } from '../../components/ui'
import { todayIso } from '../../lib/dates'
import { CATEGORY_LABELS, options } from '../../lib/labels'
import { MoneyInput } from './ItemForm'
import { requiredAmount } from './formState'
import { PurchaseDetailFields, SellerFields, type PurchaseState } from './PurchaseFields'

type Piece = { key: number; title: string; category: ItemCategory }

const emptyPurchase = (): PurchaseState => ({
  purchase_date: todayIso(),
  purchase_channel: '',
  purchase_payment_method: '',
  purchase_address: '',
  seller_name: '',
  seller_phone: '',
})

/** Achat groupé : un prix total, réparti à parts égales entre les pièces à la création. */
export function LotForm() {
  const navigate = useNavigate()
  const createLot = useCreateLot()
  const [label, setLabel] = useState('')
  const [total, setTotal] = useState('')
  const [purchase, setPurchase] = useState(emptyPurchase)
  const [pieces, setPieces] = useState<Piece[]>([
    { key: 1, title: '', category: 'furniture' },
    { key: 2, title: '', category: 'furniture' },
  ])
  const [error, setError] = useState<unknown>(null)

  function updatePiece(key: number, patch: Partial<Piece>) {
    setPieces((current) =>
      current.map((piece) => (piece.key === key ? { ...piece, ...patch } : piece)),
    )
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      const named = pieces.filter((piece) => piece.title.trim())
      if (named.length < 2) throw new Error('Un lot contient au moins deux pièces nommées.')
      const text = (value: string) => value.trim() || null
      const lot = await createLot.mutateAsync({
        label: text(label),
        total_price: requiredAmount(total, 'Prix total du lot'),
        purchase_date: purchase.purchase_date || todayIso(),
        purchase_channel: text(purchase.purchase_channel),
        purchase_payment_method: text(purchase.purchase_payment_method),
        purchase_address: text(purchase.purchase_address),
        seller_name: text(purchase.seller_name),
        seller_phone: text(purchase.seller_phone),
        items: named.map((piece) => ({ title: piece.title.trim(), category: piece.category })),
      })
      navigate(`/lots/${lot.id}`)
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Nom du lot" hint="facultatif">
        <input
          value={label}
          onChange={(event) => setLabel(event.target.value)}
          placeholder="Lot Togo gris"
          className={inputClass}
        />
      </Field>
      <Field label="Prix total du lot">
        <MoneyInput value={total} onChange={setTotal} required />
      </Field>

      <SectionTitle>Pièces du lot</SectionTitle>
      <div className="space-y-2">
        {pieces.map((piece, index) => (
          <div key={piece.key} className="flex gap-2">
            <input
              value={piece.title}
              onChange={(event) => updatePiece(piece.key, { title: event.target.value })}
              placeholder={`Pièce ${index + 1}`}
              aria-label={`Désignation de la pièce ${index + 1}`}
              className={`${inputClass} min-w-0 flex-1`}
            />
            <select
              value={piece.category}
              onChange={(event) =>
                updatePiece(piece.key, { category: event.target.value as ItemCategory })
              }
              aria-label={`Catégorie de la pièce ${index + 1}`}
              className={`${inputClass.replace('w-full', 'w-28')} shrink-0 px-2`}
            >
              {options(CATEGORY_LABELS).map(([value, name]) => (
                <option key={value} value={value}>
                  {name}
                </option>
              ))}
            </select>
            {pieces.length > 2 && (
              <button
                type="button"
                aria-label={`Retirer la pièce ${index + 1}`}
                onClick={() => setPieces(pieces.filter((other) => other.key !== piece.key))}
                className="size-12 shrink-0 rounded-lg border border-stone-300 font-bold dark:border-stone-700"
              >
                ✕
              </button>
            )}
          </div>
        ))}
      </div>
      <Button
        variant="secondary"
        className="w-full"
        onClick={() =>
          setPieces([
            ...pieces,
            { key: Math.max(...pieces.map((piece) => piece.key)) + 1, title: '', category: 'furniture' },
          ])
        }
      >
        Ajouter une pièce au lot
      </Button>
      <p className="text-sm text-stone-600 dark:text-stone-400">
        Le prix est réparti à parts égales entre les pièces. Tu pourras ajuster la répartition et
        ajouter les photos ensuite.
      </p>

      <SectionTitle>Achat</SectionTitle>
      <SellerFields state={purchase} onChange={(patch) => setPurchase({ ...purchase, ...patch })} />
      <PurchaseDetailFields
        state={purchase}
        onChange={(patch) => setPurchase({ ...purchase, ...patch })}
      />

      <ErrorText error={error} />
      <Button type="submit" disabled={createLot.isPending} className="w-full">
        {createLot.isPending ? 'Enregistrement…' : 'Enregistrer le lot'}
      </Button>
    </form>
  )
}
