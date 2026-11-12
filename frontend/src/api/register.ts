import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { apiDownload, apiFetch } from './client'

export type RegisterRow = {
  register_number: number
  item_id: number
  purchase_date: string
  description: string
  purchase_price: number
  purchase_payment_method: string | null
  purchase_address: string | null
  seller_name: string | null
  seller_phone: string | null
  lot_label: string | null
  proofs_count: number
  incomplete: boolean
  cancelled_at: string | null
  cancellation_note: string | null
}

export type Register = {
  business_name: string | null
  business_siret: string | null
  rows: RegisterRow[]
}

export type RegisterFilters = { from?: string; to?: string }

function queryString(filters: RegisterFilters): string {
  const params = new URLSearchParams()
  if (filters.from) params.set('from', filters.from)
  if (filters.to) params.set('to', filters.to)
  const query = params.toString()
  return query ? `?${query}` : ''
}

export function useRegister(filters: RegisterFilters) {
  const query = queryString(filters)
  return useQuery({
    queryKey: ['register', query],
    queryFn: () => apiFetch<Register>(`/register${query}`),
    placeholderData: keepPreviousData,
  })
}

export function downloadRegister(format: 'pdf' | 'csv', filters: RegisterFilters) {
  return apiDownload(`/register/export.${format}${queryString(filters)}`, `registre.${format}`)
}
