import { inputClass, textareaClass } from '../../components/styles'
import { Field } from '../../components/ui'

export type PurchaseState = {
  purchase_date: string
  purchase_channel: string
  purchase_payment_method: string
  purchase_address: string
  seller_name: string
  seller_phone: string
}

const CHANNELS = ['Leboncoin', 'Particulier', 'Enchères', 'Brocante', 'Vinted', 'eBay']
const PAYMENTS = ['Espèces', 'Virement', 'Carte', 'PayPal', 'Wero']

export function Suggestions({ id, values }: { id: string; values: string[] }) {
  return (
    <datalist id={id}>
      {values.map((value) => (
        <option key={value} value={value} />
      ))}
    </datalist>
  )
}

/** Vendeur et lieu d'achat : ce qui alimente le registre. Tout est facultatif. */
export function SellerFields<T extends PurchaseState>({
  state,
  onChange,
}: {
  state: T
  onChange: (patch: Partial<PurchaseState>) => void
}) {
  return (
    <>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Vendeur" hint="si connu">
          <input
            value={state.seller_name}
            onChange={(event) => onChange({ seller_name: event.target.value })}
            autoComplete="off"
            className={inputClass}
          />
        </Field>
        <Field label="Téléphone" hint="si connu">
          <input
            type="tel"
            inputMode="tel"
            value={state.seller_phone}
            onChange={(event) => onChange({ seller_phone: event.target.value })}
            autoComplete="off"
            className={inputClass}
          />
        </Field>
      </div>
      <Field label="Adresse du lieu d'achat">
        <textarea
          value={state.purchase_address}
          onChange={(event) => onChange({ purchase_address: event.target.value })}
          rows={2}
          className={textareaClass.replace('min-h-24', 'min-h-16')}
        />
      </Field>
    </>
  )
}

/** Date, canal et moyen de paiement de l'achat. */
export function PurchaseDetailFields<T extends PurchaseState>({
  state,
  onChange,
}: {
  state: T
  onChange: (patch: Partial<PurchaseState>) => void
}) {
  return (
    <>
      <Field label="Date d'achat">
        <input
          type="date"
          value={state.purchase_date}
          onChange={(event) => onChange({ purchase_date: event.target.value })}
          className={inputClass}
        />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label="Canal d'achat">
          <input
            list="purchase-channels"
            value={state.purchase_channel}
            onChange={(event) => onChange({ purchase_channel: event.target.value })}
            className={inputClass}
          />
          <Suggestions id="purchase-channels" values={CHANNELS} />
        </Field>
        <Field label="Paiement">
          <input
            list="payment-methods"
            value={state.purchase_payment_method}
            onChange={(event) => onChange({ purchase_payment_method: event.target.value })}
            className={inputClass}
          />
          <Suggestions id="payment-methods" values={PAYMENTS} />
        </Field>
      </div>
    </>
  )
}
