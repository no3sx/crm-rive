import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { Item, ItemCategory } from './items'

export type Lot = {
  id: number
  label: string | null
  total_price: number
  purchase_date: string
  seller_name: string | null
  seller_phone: string | null
  purchase_address: string | null
  notes: string | null
  items: Item[]
}

export type LotInput = {
  label: string | null
  total_price: number
  purchase_date: string
  purchase_channel: string | null
  purchase_payment_method: string | null
  purchase_address: string | null
  seller_name: string | null
  seller_phone: string | null
  items: { title: string; category: ItemCategory }[]
}

export function useLot(id: number) {
  return useQuery({ queryKey: ['lots', id], queryFn: () => apiFetch<Lot>(`/lots/${id}`) })
}

function useRefresh() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ['items'] }),
      queryClient.invalidateQueries({ queryKey: ['lots'] }),
    ])
}

export function useCreateLot() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (lot: LotInput) =>
      apiFetch<Lot>('/lots', { method: 'POST', body: JSON.stringify(lot) }),
    onSuccess: refresh,
  })
}

export function useUpdateLotPrices(id: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (prices: { item_id: number; purchase_price: number }[]) =>
      apiFetch<Lot>(`/lots/${id}/prices`, { method: 'PUT', body: JSON.stringify({ prices }) }),
    onSuccess: refresh,
  })
}
