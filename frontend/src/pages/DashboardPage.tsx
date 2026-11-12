import { Link } from 'react-router'
import { useDashboard } from '../api/dashboard'
import { cardClass } from '../components/styles'
import { ErrorText, SectionTitle } from '../components/ui'
import { Alerts } from '../features/dashboard/Alerts'
import { Gauges } from '../features/dashboard/Gauges'
import {
  Channels,
  Kpis,
  StatusCounts,
  StockProjection,
  UrssafCard,
} from '../features/dashboard/Panels'
import { formatCents } from '../lib/money'

function Hero({ label, amount }: { label: string; amount: number }) {
  return (
    <div className={`${cardClass} p-4`}>
      <p className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
        {label}
      </p>
      <p className="mt-1 text-3xl font-extrabold tracking-tight tabular-nums sm:text-4xl">
        {formatCents(amount)}
      </p>
    </div>
  )
}

export function DashboardPage() {
  const dashboard = useDashboard()

  if (dashboard.isPending) return <p className="text-stone-500">Chargement…</p>
  if (dashboard.isError) return <ErrorText error={dashboard.error} />
  const data = dashboard.data

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-extrabold tracking-tight">Tableau de bord</h1>

      <section>
        <div className="grid grid-cols-2 gap-3">
          <Hero label="Net du mois" amount={data.net_month} />
          <Hero label={`Net ${data.thresholds.year}`} amount={data.net_year} />
        </div>
        <p className="mt-2 text-sm text-stone-600 dark:text-stone-400">
          Après cotisations, coût de revient et frais généraux
          {data.income_tax_included ? ', impôt compris.' : ', hors impôt sur le revenu.'}
        </p>
      </section>

      <section className="space-y-3">
        <SectionTitle>Alertes</SectionTitle>
        <Alerts alerts={data.alerts} />
      </section>

      <section className="space-y-3">
        <SectionTitle>Stock et ventes</SectionTitle>
        <Kpis data={data} />
        <StatusCounts counts={data.items_by_status} />
      </section>

      <section className="space-y-3">
        <SectionTitle>Vente prévisionnelle du stock</SectionTitle>
        <StockProjection data={data} />
      </section>

      <section className="space-y-3">
        <div className="flex items-baseline justify-between gap-3">
          <SectionTitle>Seuils {data.thresholds.year}</SectionTitle>
          <Link to="/prestations" className="text-sm font-semibold underline">
            Saisir une prestation
          </Link>
        </div>
        <p className="text-sm text-stone-600 tabular-nums dark:text-stone-400">
          Chiffre d'affaires : {formatCents(data.thresholds.total_revenue)}, dont{' '}
          {formatCents(data.thresholds.goods_revenue)} de ventes et{' '}
          {formatCents(data.thresholds.services_revenue)} de services.
        </p>
        <Gauges gauges={data.thresholds.gauges} />
      </section>

      <section className="space-y-3">
        <SectionTitle>Prochaine déclaration URSSAF</SectionTitle>
        <UrssafCard reminder={data.urssaf} />
      </section>

      <section className="space-y-3">
        <SectionTitle>Gain net par canal</SectionTitle>
        <Channels channels={data.thresholds.channels} />
      </section>
    </div>
  )
}
