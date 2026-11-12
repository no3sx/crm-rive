import { useDeferredValue, useState } from 'react'
import type { ItemDetail } from '../../api/items'
import { useSimulation } from '../../api/simulate'
import { ErrorText, Field, SectionTitle } from '../../components/ui'
import { centsToInput, parseEuros } from '../../lib/money'
import { MoneyInput } from '../stock/ItemForm'
import { SimulationResult } from './SimulationResult'

const cents = (value: string) => (value.trim() ? parseEuros(value) : 0)

/** Simulateur de prix de vente sur la fiche : le net s'affiche pendant la saisie. */
export function ItemSimulator({ item }: { item: ItemDetail }) {
  const [price, setPrice] = useState(centsToInput(item.listed_price ?? item.target_price))
  const [fees, setFees] = useState('')
  const [shipping, setShipping] = useState('')
  const deferred = useDeferredValue({ price, fees, shipping })

  const resale = deferred.price.trim() ? parseEuros(deferred.price) : null
  const platformFees = cents(deferred.fees)
  const shippingCost = cents(deferred.shipping)
  const valid = resale !== null && platformFees !== null && shippingCost !== null
  const simulation = useSimulation(
    valid
      ? {
          item_id: item.id,
          resale_price: resale,
          platform_fees: platformFees,
          shipping_cost: shippingCost,
        }
      : null,
  )

  return (
    <section className="space-y-3">
      <SectionTitle>Simuler un prix de vente</SectionTitle>
      <Field label="Prix de vente">
        <MoneyInput value={price} onChange={setPrice} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Commission">
          <MoneyInput value={fees} onChange={setFees} />
        </Field>
        <Field label="Port payé">
          <MoneyInput value={shipping} onChange={setShipping} />
        </Field>
      </div>
      <ErrorText error={simulation.error} />
      {valid && simulation.data && (
        <SimulationResult
          result={simulation.data}
          showMaxPurchase={false}
          stale={simulation.isPlaceholderData}
        />
      )}
    </section>
  )
}
