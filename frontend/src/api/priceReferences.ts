import { useMutation, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { ItemCondition } from './items'
import { useRefreshAll } from './refresh'

export type PriceReference = {
  id: number
  brand: string
  model: string
  variant: string | null
  condition: ItemCondition | null
  price: number
  source: string | null
  observed_at: string
  is_sold_price: boolean
}

export type PriceReferenceInput = Omit<PriceReference, 'id'>

/** Statistiques d'un modèle, calculées par l'API. */
export type ModelStats = {
  brand: string
  model: string
  count: number
  sold_count: number
  median: number
  min: number
  max: number
  last_observed_at: string
}

export function useModelStats() {
  return useQuery({
    queryKey: ['price-references', 'stats'],
    queryFn: () => apiFetch<ModelStats[]>('/price-references/stats'),
  })
}

export function useReferences(brand: string, model: string, enabled: boolean) {
  const query = new URLSearchParams({ brand, model }).toString()
  return useQuery({
    queryKey: ['price-references', 'list', query],
    queryFn: () => apiFetch<PriceReference[]>(`/price-references?${query}`),
    enabled,
  })
}

export function useAddReference() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (reference: PriceReferenceInput) =>
      apiFetch<PriceReference>('/price-references', {
        method: 'POST',
        body: JSON.stringify(reference),
      }),
    onSuccess: refresh,
  })
}

export function useDeleteReference() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (id: number) => apiFetch<void>(`/price-references/${id}`, { method: 'DELETE' }),
    onSuccess: refresh,
  })
}
