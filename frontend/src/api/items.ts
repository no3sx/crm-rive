import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { shrinkImage } from '../lib/image'
import { apiFetch } from './client'
import type { Sale } from './sales'

export type ItemCategory = 'furniture' | 'cards' | 'watch' | 'other'
export type ItemStatus =
  | 'achete'
  | 'en_preparation'
  | 'chez_prestataire'
  | 'en_vente'
  | 'reserve'
  | 'vendu'
export type ItemCondition =
  | 'neuf'
  | 'tres_bon'
  | 'bon'
  | 'a_nettoyer'
  | 'a_retapisser'
  | 'a_reviser'
export type ExpenseType =
  | 'transport'
  | 'nettoyage'
  | 'tapissier'
  | 'revision'
  | 'authentification'
  | 'plateforme'
  | 'autre'
export type PhotoKind = 'piece' | 'justificatif'

/** Champs modifiables d'une pièce. Montants en centimes, dates au format AAAA-MM-JJ. */
export type ItemFields = {
  title: string
  category: ItemCategory
  brand: string | null
  model: string | null
  description: string | null
  condition: ItemCondition | null
  status: ItemStatus
  location: string | null
  purchase_date: string
  purchase_price: number
  purchase_channel: string | null
  purchase_payment_method: string | null
  purchase_address: string | null
  seller_name: string | null
  seller_phone: string | null
  target_price: number | null
  listed_price: number | null
  listed_at: string | null
  notes: string | null
}

export type Item = ItemFields & {
  id: number
  register_number: number
  lot_id: number | null
  cancelled_at: string | null
  cancellation_note: string | null
  cover_photo_url: string | null
  expenses_total: number
  cost_price: number
  days_in_stock: number
}

export type Photo = { id: number; kind: PhotoKind; url: string; position: number }

export type Expense = {
  id: number
  item_id: number | null
  type: ExpenseType
  amount: number
  date: string
  note: string | null
}

export type LotPiece = {
  id: number
  register_number: number
  title: string
  purchase_price: number
  cancelled_at: string | null
}

export type ItemDetail = Item & {
  photos: Photo[]
  expenses: Expense[]
  lot: {
    id: number
    label: string | null
    total_price: number
    purchase_date: string
    items: LotPiece[]
  } | null
  /** Historique des ventes de la pièce, annulées comprises. */
  sales: Sale[]
}

export type ItemFilters = { status?: ItemStatus; category?: ItemCategory; q?: string }

/** Adresse d'une photo servie par l'API. */
export function photoSrc(url: string): string {
  return `/api${url}`
}

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) })

export function useItems(filters: ItemFilters) {
  const params = new URLSearchParams()
  if (filters.status) params.set('status', filters.status)
  if (filters.category) params.set('category', filters.category)
  if (filters.q?.trim()) params.set('q', filters.q.trim())
  const query = params.toString()
  return useQuery({
    queryKey: ['items', 'list', query],
    queryFn: () => apiFetch<Item[]>(`/items${query ? `?${query}` : ''}`),
    placeholderData: keepPreviousData,
  })
}

export function useItem(id: number) {
  return useQuery({
    queryKey: ['items', 'detail', id],
    queryFn: () => apiFetch<ItemDetail>(`/items/${id}`),
  })
}

/** Après toute modification : les listes, les fiches et les lots sont rechargés. */
function useRefresh() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all(
      ['items', 'lots', 'sales', 'expenses'].map((key) =>
        queryClient.invalidateQueries({ queryKey: [key] }),
      ),
    )
}

export function useCreateItem() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (fields: Partial<ItemFields>) =>
      apiFetch<ItemDetail>('/items', json('POST', fields)),
    onSuccess: refresh,
  })
}

export function useUpdateItem(id: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (changes: Partial<ItemFields>) =>
      apiFetch<ItemDetail>(`/items/${id}`, json('PATCH', changes)),
    onSuccess: refresh,
  })
}

export function useCancelItem(id: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (note: string) => apiFetch<ItemDetail>(`/items/${id}`, json('DELETE', { note })),
    onSuccess: refresh,
  })
}

export async function uploadPhoto(itemId: number, file: File, kind: PhotoKind): Promise<Photo> {
  const form = new FormData()
  form.append('file', await shrinkImage(file), 'photo.jpg')
  form.append('kind', kind)
  return apiFetch<Photo>(`/items/${itemId}/photos`, { method: 'POST', body: form })
}

export function useUploadPhotos(itemId: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: async ({ files, kind }: { files: File[]; kind: PhotoKind }) => {
      // L'une après l'autre : l'ordre des photos reste celui de la sélection.
      for (const file of files) await uploadPhoto(itemId, file, kind)
    },
    onSettled: refresh,
  })
}

export function useDeletePhoto(itemId: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (photoId: number) =>
      apiFetch<void>(`/items/${itemId}/photos/${photoId}`, { method: 'DELETE' }),
    onSuccess: refresh,
  })
}

export type ExpenseInput = { type: ExpenseType; amount: number; date: string; note: string | null }

/** Frais d'une pièce, ou frais général quand `itemId` est null. */
export function useAddExpense(itemId: number | null) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (expense: ExpenseInput) =>
      apiFetch<Expense>(
        itemId === null ? '/expenses' : `/items/${itemId}/expenses`,
        json('POST', expense),
      ),
    onSuccess: refresh,
  })
}

export function useDeleteExpense() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (expenseId: number) =>
      apiFetch<void>(`/expenses/${expenseId}`, { method: 'DELETE' }),
    onSuccess: refresh,
  })
}
