// Formulaire des réglages : description des champs et conversions texte ↔ valeurs de l'API.

import type { Settings } from '../../api/settings'
import { centsToInput, parseEuros } from '../../lib/money'

export type FieldKind = 'percent' | 'money' | 'date' | 'list' | 'count' | 'text'

type TextKey = Exclude<keyof Settings, 'income_tax_withholding_enabled' | 'urssaf_frequency'>

export type FieldDef = {
  key: TextKey
  label: string
  kind: FieldKind
  optional?: boolean
  hint?: string
}

export type Section = { title: string; note?: string; fields: FieldDef[] }

export const SECTIONS: Section[] = [
  {
    title: 'Entreprise',
    note: 'Repris en tête du registre exporté en PDF.',
    fields: [
      { key: 'business_name', label: "Nom de l'entreprise", kind: 'text', optional: true },
      { key: 'business_siret', label: 'SIRET', kind: 'text', optional: true },
    ],
  },
  {
    title: 'Vente de marchandises',
    fields: [
      { key: 'rate_social_goods_bp', label: 'Cotisations sociales', kind: 'percent' },
      { key: 'rate_training_goods_bp', label: 'Formation professionnelle', kind: 'percent' },
      {
        key: 'rate_income_tax_goods_bp',
        label: 'Impôt (versement libératoire)',
        kind: 'percent',
        hint: 'si activé',
      },
    ],
  },
  {
    title: 'Prestations (BNC)',
    note: 'Ces taux servent seulement à estimer les cotisations dans le rappel URSSAF.',
    fields: [
      { key: 'rate_social_bnc_bp', label: 'Cotisations sociales', kind: 'percent', optional: true },
      {
        key: 'rate_income_tax_bnc_bp',
        label: 'Impôt (versement libératoire)',
        kind: 'percent',
        hint: 'si activé',
      },
    ],
  },
  {
    title: 'ACRE',
    note: "Jusqu'à la date de fin incluse, les taux ACRE remplacent les taux normaux.",
    fields: [
      { key: 'acre_end_date', label: "Fin de l'ACRE", kind: 'date', optional: true },
      { key: 'acre_rate_social_goods_bp', label: 'Cotisations vente', kind: 'percent', optional: true },
      { key: 'acre_rate_social_bnc_bp', label: 'Cotisations BNC', kind: 'percent', optional: true },
    ],
  },
  {
    title: 'Franchise de TVA',
    fields: [
      { key: 'vat_threshold_goods', label: 'Seuil ventes', kind: 'money' },
      { key: 'vat_threshold_goods_upper', label: 'Seuil majoré ventes', kind: 'money' },
      { key: 'vat_threshold_services', label: 'Seuil services', kind: 'money' },
      { key: 'vat_threshold_services_upper', label: 'Seuil majoré services', kind: 'money' },
    ],
  },
  {
    title: 'Plafonds du régime micro',
    note: "L'année de création, les plafonds sont réduits au prorata à partir du début d'activité.",
    fields: [
      { key: 'micro_ceiling_goods', label: 'Plafond ventes', kind: 'money' },
      { key: 'micro_ceiling_services', label: 'Plafond services', kind: 'money' },
      { key: 'activity_start_date', label: "Début d'activité", kind: 'date', optional: true },
    ],
  },
  {
    title: 'Alertes',
    fields: [
      {
        key: 'threshold_alert_percents',
        label: 'Paliers des seuils',
        kind: 'list',
        hint: 'en %, séparés par des virgules',
      },
      {
        key: 'stock_alert_days',
        label: 'Paliers du stock',
        kind: 'list',
        hint: 'jours en vente',
      },
      { key: 'min_net_target', label: 'Net minimum visé par pièce', kind: 'money' },
      { key: 'dac7_amount_threshold', label: 'DAC7 : montant par canal', kind: 'money' },
      { key: 'dac7_sales_count_threshold', label: 'DAC7 : nombre de ventes', kind: 'count' },
    ],
  },
]

const FIELDS = SECTIONS.flatMap((section) => section.fields)

export type SettingsFormState = {
  values: Record<TextKey, string>
  withholding: boolean
  frequency: Settings['urssaf_frequency']
}

function toText(value: Settings[TextKey], kind: FieldKind): string {
  if (value === null) return ''
  if (kind === 'percent') return String((value as number) / 100).replace('.', ',')
  if (kind === 'money') return centsToInput(value as number)
  if (kind === 'list') return (value as number[]).join(', ')
  return String(value)
}

export function settingsFormFrom(settings: Settings): SettingsFormState {
  const values = {} as Record<TextKey, string>
  for (const field of FIELDS) values[field.key] = toText(settings[field.key], field.kind)
  return {
    values,
    withholding: settings.income_tax_withholding_enabled,
    frequency: settings.urssaf_frequency,
  }
}

function parse(field: FieldDef, text: string): Settings[TextKey] {
  const value = text.trim()
  const fail = (expected: string): never => {
    throw new Error(`${field.label} : ${expected}`)
  }
  if (!value) return field.optional ? null : fail('ce champ est obligatoire.')
  switch (field.kind) {
    case 'percent': {
      if (!/^\d+([.,]\d{1,2})?$/.test(value)) fail('pourcentage illisible (exemple : 12,3).')
      return Math.round(Number(value.replace(',', '.')) * 100)
    }
    case 'money':
      return parseEuros(value) ?? fail('montant illisible (exemple : 85000).')
    case 'count':
      return /^\d+$/.test(value) ? Number(value) : fail('nombre entier attendu.')
    case 'list': {
      const parts = value.split(/[,;\s]+/).filter(Boolean)
      if (!parts.every((part) => /^\d+$/.test(part))) fail('liste de nombres entiers attendue.')
      return parts.map(Number)
    }
    case 'date':
    case 'text':
      return value
  }
}

/** Convertit la saisie pour l'API. Lève une erreur avec un message à afficher. */
export function settingsFormToSettings(form: SettingsFormState): Settings {
  const settings: Record<string, unknown> = {
    income_tax_withholding_enabled: form.withholding,
    urssaf_frequency: form.frequency,
  }
  for (const field of FIELDS) settings[field.key] = parse(field, form.values[field.key])
  return settings as Settings
}
