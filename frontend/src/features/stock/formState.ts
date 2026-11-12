// État du formulaire d'une pièce : tout est texte pendant la saisie, converti à l'envoi.

import type { ItemCategory, ItemCondition, ItemFields } from '../../api/items'
import { todayIso } from '../../lib/dates'
import { centsToInput, parseEuros } from '../../lib/money'

export type ItemFormState = {
  title: string
  category: ItemCategory
  brand: string
  model: string
  description: string
  condition: ItemCondition | ''
  location: string
  purchase_date: string
  purchase_price: string
  purchase_channel: string
  purchase_payment_method: string
  purchase_address: string
  seller_name: string
  seller_phone: string
  target_price: string
  listed_price: string
  listed_at: string
  notes: string
}

/** Champs repris d'un formulaire sans la pièce elle-même : `status` se change ailleurs. */
export type ItemFormFields = Omit<ItemFields, 'status'>

export function emptyItemForm(): ItemFormState {
  return {
    title: '',
    category: 'furniture',
    brand: '',
    model: '',
    description: '',
    condition: '',
    location: '',
    purchase_date: todayIso(),
    purchase_price: '',
    purchase_channel: '',
    purchase_payment_method: '',
    purchase_address: '',
    seller_name: '',
    seller_phone: '',
    target_price: '',
    listed_price: '',
    listed_at: '',
    notes: '',
  }
}

export function itemFormFrom(item: ItemFields): ItemFormState {
  return {
    title: item.title,
    category: item.category,
    brand: item.brand ?? '',
    model: item.model ?? '',
    description: item.description ?? '',
    condition: item.condition ?? '',
    location: item.location ?? '',
    purchase_date: item.purchase_date,
    purchase_price: centsToInput(item.purchase_price),
    purchase_channel: item.purchase_channel ?? '',
    purchase_payment_method: item.purchase_payment_method ?? '',
    purchase_address: item.purchase_address ?? '',
    seller_name: item.seller_name ?? '',
    seller_phone: item.seller_phone ?? '',
    target_price: centsToInput(item.target_price),
    listed_price: centsToInput(item.listed_price),
    listed_at: item.listed_at ?? '',
    notes: item.notes ?? '',
  }
}

const text = (value: string): string | null => value.trim() || null

/** Montant facultatif : null si vide ; lève une erreur lisible s'il est mal écrit. */
export function optionalAmount(value: string, label: string): number | null {
  if (!value.trim()) return null
  const cents = parseEuros(value)
  if (cents === null) throw new Error(`${label} : montant illisible (exemple : 1400 ou 1400,50).`)
  return cents
}

export function requiredAmount(value: string, label: string): number {
  const cents = optionalAmount(value, label)
  if (cents === null) throw new Error(`${label} : indique un montant.`)
  return cents
}

/** Convertit la saisie pour l'API. Lève une erreur avec un message à afficher. */
export function itemFormToFields(form: ItemFormState): ItemFormFields {
  if (!form.title.trim()) throw new Error('Indique le modèle ou la désignation de la pièce.')
  return {
    title: form.title.trim(),
    category: form.category,
    brand: text(form.brand),
    model: text(form.model),
    description: text(form.description),
    condition: form.condition || null,
    location: text(form.location),
    purchase_date: form.purchase_date || todayIso(),
    purchase_price: requiredAmount(form.purchase_price, "Prix d'achat"),
    purchase_channel: text(form.purchase_channel),
    purchase_payment_method: text(form.purchase_payment_method),
    purchase_address: text(form.purchase_address),
    seller_name: text(form.seller_name),
    seller_phone: text(form.seller_phone),
    target_price: optionalAmount(form.target_price, 'Prix cible'),
    listed_price: optionalAmount(form.listed_price, 'Prix affiché'),
    listed_at: form.listed_at || null,
    notes: text(form.notes),
  }
}
