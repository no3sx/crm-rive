import { useState, type FormEvent } from 'react'
import type { ItemDetail } from '../../api/items'
import { useSellItem } from '../../api/sales'
import { cardClass, inputClass } from '../../components/styles'
import { Button, ErrorText, Field } from '../../components/ui'
import { todayIso } from '../../lib/dates'
import { centsToInput } from '../../lib/money'
import { optionalAmount, requiredAmount } from '../stock/formState'
import { MoneyInput } from '../stock/ItemForm'
import { Suggestions } from '../stock/PurchaseFields'

const CHANNELS = [
  'leboncoin',
  'selency',
  'instagram',
  'site',
  'ebay',
  'cardmarket',
  'vinted',
  'main propre',
]
const PAYMENTS = ['Virement', 'Espèces', 'Carte', 'PayPal', 'Wero']

/** Bouton « Vendre » : enregistre la vente et passe la pièce en « vendu ». */
export function SellForm({ item, onDone }: { item: ItemDetail; onDone: () => void }) {
  const sell = useSellItem(item.id)
  const [price, setPrice] = useState(centsToInput(item.listed_price))
  const [date, setDate] = useState(todayIso)
  const [channel, setChannel] = useState('')
  const [shippingCharged, setShippingCharged] = useState('')
  const [platformFees, setPlatformFees] = useState('')
  const [shippingCost, setShippingCost] = useState('')
  const [payment, setPayment] = useState('')
  const [buyer, setBuyer] = useState('')
  const [error, setError] = useState<unknown>(null)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      if (!channel.trim()) throw new Error('Indique le canal de vente.')
      await sell.mutateAsync({
        sale_price: requiredAmount(price, 'Prix de vente'),
        sale_date: date || todayIso(),
        channel: channel.trim(),
        shipping_charged: optionalAmount(shippingCharged, "Port facturé à l'acheteur") ?? 0,
        platform_fees: optionalAmount(platformFees, 'Commission de la plateforme') ?? 0,
        shipping_cost: optionalAmount(shippingCost, 'Port payé au transporteur') ?? 0,
        payment_method: payment.trim() || null,
        buyer_name: buyer.trim() || null,
      })
      onDone()
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <form onSubmit={submit} className={`${cardClass} space-y-4 p-3`}>
      <Field label="Prix de vente" hint="hors port">
        <MoneyInput value={price} onChange={setPrice} required />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Canal">
          <input
            list="sale-channels"
            value={channel}
            onChange={(event) => setChannel(event.target.value)}
            required
            autoCapitalize="none"
            className={inputClass}
          />
          <Suggestions id="sale-channels" values={CHANNELS} />
        </Field>
        <Field label="Date de vente">
          <input
            type="date"
            value={date}
            max={todayIso()}
            min={item.purchase_date}
            onChange={(event) => setDate(event.target.value)}
            className={inputClass}
          />
        </Field>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Port facturé" hint="à l'acheteur">
          <MoneyInput value={shippingCharged} onChange={setShippingCharged} />
        </Field>
        <Field label="Port payé" hint="au transporteur">
          <MoneyInput value={shippingCost} onChange={setShippingCost} />
        </Field>
      </div>
      <Field label="Commission de la plateforme">
        <MoneyInput value={platformFees} onChange={setPlatformFees} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Paiement">
          <input
            list="sale-payments"
            value={payment}
            onChange={(event) => setPayment(event.target.value)}
            className={inputClass}
          />
          <Suggestions id="sale-payments" values={PAYMENTS} />
        </Field>
        <Field label="Acheteur" hint="facultatif">
          <input
            value={buyer}
            onChange={(event) => setBuyer(event.target.value)}
            autoComplete="off"
            className={inputClass}
          />
        </Field>
      </div>
      <ErrorText error={error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={sell.isPending} className="flex-1">
          {sell.isPending ? 'Enregistrement…' : 'Enregistrer la vente'}
        </Button>
        <Button variant="secondary" onClick={onDone}>
          Retour
        </Button>
      </div>
    </form>
  )
}
