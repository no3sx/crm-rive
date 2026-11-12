import { useQuery } from '@tanstack/react-query'
import { apiFetch } from './client'
import type { ItemStatus } from './items'

export type Gauge = {
  key: string
  label: string
  basis: string
  revenue: number
  limit: number
  percent_bp: number
  alert_percent: number | null
  upper_limit: number | null
  upper_exceeded: boolean
  prorated: boolean
}

export type ChannelTotals = {
  channel: string
  sales_count: number
  revenue: number
  net: number
  dac7_alert: boolean
}

export type Alert = {
  kind: 'seuil' | 'dac7' | 'stock' | 'urssaf'
  severity: 'critical' | 'warning' | 'info'
  title: string
  message: string
  item_id: number | null
}

export type UrssafReminder = {
  frequency: 'mensuelle' | 'trimestrielle'
  period_start: string
  period_end: string
  due_date: string
  period_complete: boolean
  days_left: number
  goods_revenue: number
  services_revenue: number
  estimated_goods_contributions: number
  estimated_services_contributions: number | null
}

export type Projection = {
  count: number
  missing: number
  revenue: number
  cost_price: number
  net: number
}

/** Tout est calculé par l'API ; l'écran ne fait qu'afficher. */
export type Dashboard = {
  today: string
  income_tax_included: boolean
  net_month: number
  net_year: number
  sales_count_year: number
  average_net_per_sale: number | null
  average_days_to_sell: number | null
  stock_value: number
  stock_count: number
  projection_listed: Projection
  projection_target: Projection
  items_by_status: Record<ItemStatus, number>
  thresholds: {
    year: number
    goods_revenue: number
    services_revenue: number
    total_revenue: number
    gauges: Gauge[]
    channels: ChannelTotals[]
  }
  urssaf: UrssafReminder
  alerts: Alert[]
}

export function useDashboard() {
  return useQuery({ queryKey: ['dashboard'], queryFn: () => apiFetch<Dashboard>('/dashboard') })
}
