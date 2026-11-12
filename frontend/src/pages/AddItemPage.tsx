import { useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'
import { uploadPhoto, useCreateItem } from '../api/items'
import { Button, Chip, ErrorText } from '../components/ui'
import { ItemForm } from '../features/stock/ItemForm'
import { emptyItemForm, itemFormToFields } from '../features/stock/formState'
import { LotForm } from '../features/stock/LotForm'
import { PhotoPicker } from '../features/stock/PhotoPicker'

/** Ajout rapide : pensé pour le téléphone, pendant l'achat. Modèle, prix, vendeur, photo. */
export function AddItemPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const createItem = useCreateItem()
  const [kind, setKind] = useState<'piece' | 'lot'>('piece')
  const [form, setForm] = useState(emptyItemForm)
  const [photos, setPhotos] = useState<File[]>([])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSaving(true)
    try {
      const item = await createItem.mutateAsync(itemFormToFields(form))
      let photoError: unknown = null
      for (const photo of photos) {
        try {
          await uploadPhoto(item.id, photo, 'piece')
        } catch (caught) {
          photoError = caught
        }
      }
      await queryClient.invalidateQueries({ queryKey: ['items'] })
      // La pièce est enregistrée même si une photo n'est pas passée : on le signale sur la fiche.
      navigate(`/stock/${item.id}`, {
        state: photoError ? { notice: "La pièce est enregistrée, mais une photo n'a pas pu être envoyée." } : null,
      })
    } catch (caught) {
      setError(caught)
      setSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="text-3xl font-extrabold tracking-tight">Ajouter</h1>
      <Link to="/simulateur" className="mt-1 inline-block text-sm font-semibold underline">
        Simuler avant d'acheter
      </Link>
      <div className="mt-4 flex gap-2">
        <Chip active={kind === 'piece'} onClick={() => setKind('piece')}>
          Une pièce
        </Chip>
        <Chip active={kind === 'lot'} onClick={() => setKind('lot')}>
          Un lot
        </Chip>
      </div>

      <div className="mt-5">
        {kind === 'lot' ? (
          <LotForm />
        ) : (
          <form onSubmit={submit} className="space-y-4">
            <ItemForm
              mode="create"
              state={form}
              onChange={(patch) => setForm({ ...form, ...patch })}
              photos={<PhotoPicker files={photos} onChange={setPhotos} />}
            />
            <ErrorText error={error} />
            <Button type="submit" disabled={saving} className="w-full">
              {saving ? 'Enregistrement…' : 'Enregistrer la pièce'}
            </Button>
          </form>
        )}
      </div>
    </div>
  )
}
