import { useState, type FormEvent } from 'react'
import { useCancelItem, useUpdateItem, type ItemDetail } from '../../api/items'
import { cardClass, textareaClass } from '../../components/styles'
import { Button, ErrorText, Field } from '../../components/ui'
import { ItemForm } from './ItemForm'
import { itemFormFrom, itemFormToFields } from './formState'

/** Formulaire de modification d'une pièce existante. */
export function ItemEditForm({ item, onDone }: { item: ItemDetail; onDone: () => void }) {
  const update = useUpdateItem(item.id)
  const [form, setForm] = useState(() => itemFormFrom(item))
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await update.mutateAsync(itemFormToFields(form))
      onDone()
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <ItemForm
        mode="edit"
        state={form}
        onChange={(patch) => setForm({ ...form, ...patch })}
        priceLocked={item.lot_id !== null}
      />
      <ErrorText error={error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={update.isPending} className="flex-1">
          {update.isPending ? 'Enregistrement…' : 'Enregistrer'}
        </Button>
        <Button variant="secondary" onClick={onDone}>
          Abandonner
        </Button>
      </div>
    </form>
  )
}

/** Annulation avec mention : la pièce sort du stock mais reste au registre. */
export function CancelItem({ item }: { item: ItemDetail }) {
  const cancel = useCancelItem(item.id)
  const [open, setOpen] = useState(false)
  const [note, setNote] = useState('')

  if (!open) {
    return (
      <Button variant="danger" className="w-full" onClick={() => setOpen(true)}>
        Annuler cette pièce
      </Button>
    )
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        cancel.mutate(note)
      }}
      className={`${cardClass} space-y-3 p-3`}
    >
      <p className="text-sm text-stone-600 dark:text-stone-400">
        La pièce sort du stock. Sa ligne et son numéro restent au registre, avec la mention
        ci-dessous. Cette action ne se défait pas.
      </p>
      <Field label="Motif de l'annulation">
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)}
          required
          placeholder="Saisie en double, achat annulé…"
          className={textareaClass.replace('min-h-24', 'min-h-16')}
        />
      </Field>
      <ErrorText error={cancel.error} />
      <div className="flex gap-2">
        <Button type="submit" variant="danger" disabled={cancel.isPending} className="flex-1">
          {cancel.isPending ? 'Annulation…' : "Confirmer l'annulation"}
        </Button>
        <Button variant="secondary" onClick={() => setOpen(false)}>
          Retour
        </Button>
      </div>
    </form>
  )
}
