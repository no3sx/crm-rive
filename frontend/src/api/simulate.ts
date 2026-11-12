import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { ModelStats } from './priceReferences'

export type SimulationInput = {
  item_id?: number
  purchase_price?: number
  estimated_expenses?: number
  resale_price: number
  shipping_charged?: number
  platform_fees?: number
  shipping_cost?: number
  brand?: string
  model?: string
}

/** Résultat calculé par l'API (aucun calcul dans l'interface). */
export type Simulation = {
  purchase_price: number
  expenses_total: number
  revenue: number
  levies: { social: number; income_tax: number; training: number; total: number }
  rate_social_bp: number
  rate_income_tax_bp: number
  rate_training_bp: number
  income_tax_included: boolean
  cost_price: number
  platform_fees: number
  shipping_cost: number
  net: number
  net_margin_bp: number | null
  yield_bp: number | null
  min_net_target: number
  max_purchase_price: number | null
  break_even_price: number | null
  reference: ModelStats | null
}

/** Simulation « en direct » : recalculée par l'API à chaque saisie valide. */
export function useSimulation(input: SimulationInput | null) {
  return useQuery({
    queryKey: ['simulate', input],
    queryFn: () =>
      apiFetch<Simulation>('/simulate', { method: 'POST', body: JSON.stringify(input) }),
    enabled: input !== null,
    placeholderData: keepPreviousData,
    staleTime: 0,
  })
}
