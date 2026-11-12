import { useMutation, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import { useRefreshAll } from './refresh'

/** Réglages fiscaux. Taux en points de base (12,3 % = 1230), montants en centimes. */
export type Settings = {
  business_name: string | null
  business_siret: string | null
  rate_social_goods_bp: number
  rate_income_tax_goods_bp: number
  rate_training_goods_bp: number
  rate_social_bnc_bp: number | null
  rate_income_tax_bnc_bp: number
  income_tax_withholding_enabled: boolean
  acre_end_date: string | null
  acre_rate_social_goods_bp: number | null
  acre_rate_social_bnc_bp: number | null
  vat_threshold_goods: number
  vat_threshold_goods_upper: number
  vat_threshold_services: number
  vat_threshold_services_upper: number
  micro_ceiling_goods: number
  micro_ceiling_services: number
  activity_start_date: string | null
  threshold_alert_percents: number[]
  dac7_amount_threshold: number
  dac7_sales_count_threshold: number
  stock_alert_days: number[]
  min_net_target: number
  urssaf_frequency: 'mensuelle' | 'trimestrielle'
}

export function useSettings() {
  return useQuery({ queryKey: ['settings'], queryFn: () => apiFetch<Settings>('/settings') })
}

export function useUpdateSettings() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (settings: Settings) =>
      apiFetch<Settings>('/settings', { method: 'PUT', body: JSON.stringify(settings) }),
    onSuccess: refresh,
  })
}
