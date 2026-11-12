import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiDownload, apiFetch } from './client'
import type { Expense } from './items'

/** Vente d'une pièce, avec son net calculé par l'API. Montants en centimes, taux en points de base. */
export type Sale = {
  id: number
  item_id: number
  sale_date: string
  sale_price: number
  shipping_charged: number
  platform_fees: number
  shipping_cost: number
  channel: string
  payment_method: string | null
  buyer_name: string | null
  cancelled_at: string | null
  cancellation_note: string | null
  rate_social_bp: number
  rate_income_tax_bp: number
  rate_training_bp: number
  item_title: string
  item_register_number: number
  item_cover_photo_url: string | null
  purchase_date: string
  purchase_price: number
  expenses_total: number
  revenue: number
  levies: { social: number; income_tax: number; training: number; total: number }
  cost_price: number
  net: number
  net_margin_bp: number | null
  yield_bp: number | null
  days_in_stock: number | null
  income_tax_included: boolean
}

export type MonthTotals = {
  month: string
  sales_count: number
  revenue: number
  levies: number
  sales_net: number
  general_expenses: number
  net: number
}

export type SaleInput = {
  sale_price: number
  sale_date: string
  channel: string
  shipping_charged: number
  platform_fees: number
  shipping_cost: number
  payment_method: string | null
  buyer_name: string | null
}

export type SalesFilters = { from?: string; to?: string; channel?: string }

function queryString(filters: SalesFilters): string {
  const params = new URLSearchParams()
  if (filters.from) params.set('from', filters.from)
  if (filters.to) params.set('to', filters.to)
  if (filters.channel) params.set('channel', filters.channel)
  const query = params.toString()
  return query ? `?${query}` : ''
}

export function useSales(filters: SalesFilters) {
  const query = queryString(filters)
  return useQuery({
    queryKey: ['sales', query],
    queryFn: () => apiFetch<{ sales: Sale[]; months: MonthTotals[] }>(`/sales${query}`),
    placeholderData: keepPreviousData,
  })
}

export function downloadSalesCsv(filters: SalesFilters): Promise<void> {
  return apiDownload(`/export/sales.csv${queryString(filters)}`, 'ventes.csv')
}

export function useGeneralExpenses() {
  return useQuery({
    queryKey: ['expenses', 'general'],
    queryFn: () => apiFetch<Expense[]>('/expenses?general=true'),
  })
}

/** Une vente change le stock, les fiches et les totaux : tout est rechargé. */
function useRefresh() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all(
      ['items', 'lots', 'sales'].map((key) => queryClient.invalidateQueries({ queryKey: [key] })),
    )
}

export function useSellItem(itemId: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (sale: SaleInput) =>
      apiFetch<Sale>(`/items/${itemId}/sell`, { method: 'POST', body: JSON.stringify(sale) }),
    onSuccess: refresh,
  })
}

export function useCancelSale() {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: ({ saleId, note }: { saleId: number; note: string | null }) =>
      apiFetch<Sale>(`/sales/${saleId}`, { method: 'DELETE', body: JSON.stringify({ note }) }),
    onSuccess: refresh,
  })
}
