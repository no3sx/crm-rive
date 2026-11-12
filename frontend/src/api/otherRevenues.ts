import { useMutation, useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import { useRefreshAll } from './refresh'

export type ActivityType = 'services_bnc' | 'services_bic'

/** Chiffre d'affaires hors revente (prestations), compté dans les seuils. */
export type OtherRevenue = {
  id: number
  date: string
  amount: number
  activity_type: ActivityType
  label: string | null
}

export type OtherRevenueInput = Omit<OtherRevenue, 'id'>

export function useOtherRevenues() {
  return useQuery({
    queryKey: ['other-revenues'],
    queryFn: () => apiFetch<OtherRevenue[]>('/other-revenues'),
  })
}

export function useAddOtherRevenue() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (revenue: OtherRevenueInput) =>
      apiFetch<OtherRevenue>('/other-revenues', { method: 'POST', body: JSON.stringify(revenue) }),
    onSuccess: refresh,
  })
}

export function useDeleteOtherRevenue() {
  const refresh = useRefreshAll()
  return useMutation({
    mutationFn: (id: number) => apiFetch<void>(`/other-revenues/${id}`, { method: 'DELETE' }),
    onSuccess: refresh,
  })
}
