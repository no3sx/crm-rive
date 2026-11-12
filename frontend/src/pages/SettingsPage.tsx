import { useState, type FormEvent } from 'react'
import { useSettings, useUpdateSettings, type Settings } from '../api/settings'
import { cardClass, inputClass } from '../components/styles'
import { Button, ErrorText, Field, SectionTitle } from '../components/ui'
import {
  SECTIONS,
  settingsFormFrom,
  settingsFormToSettings,
  type FieldDef,
} from '../features/settings/settingsForm'

const UNITS: Partial<Record<FieldDef['kind'], string>> = { percent: '%', money: '€' }

function SettingInput({
  field,
  value,
  onChange,
}: {
  field: FieldDef
  value: string
  onChange: (value: string) => void
}) {
  const unit = UNITS[field.kind]
  return (
    <Field label={field.label} hint={field.hint ?? (field.optional ? 'facultatif' : undefined)}>
      <div className="relative">
        <input
          type={field.kind === 'date' ? 'date' : 'text'}
          inputMode={['date', 'text', 'list'].includes(field.kind) ? undefined : 'decimal'}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          required={!field.optional}
          autoComplete="off"
          className={`${inputClass} tabular-nums ${unit ? 'pr-9' : ''}`}
        />
        {unit && (
          <span className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-stone-500">
            {unit}
          </span>
        )}
      </div>
    </Field>
  )
}

function SettingsForm({ settings }: { settings: Settings }) {
  const update = useUpdateSettings()
  const [form, setForm] = useState(() => settingsFormFrom(settings))
  const [error, setError] = useState<unknown>(null)
  const [saved, setSaved] = useState(false)

  function change(patch: Partial<typeof form>) {
    setSaved(false)
    setForm({ ...form, ...patch })
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSaved(false)
    try {
      await update.mutateAsync(settingsFormToSettings(form))
      setSaved(true)
    } catch (caught) {
      setError(caught)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-6">
      {SECTIONS.map((section) => (
        <section key={section.title} className="space-y-3">
          <SectionTitle>{section.title}</SectionTitle>
          {section.note && (
            <p className="text-sm text-stone-600 dark:text-stone-400">{section.note}</p>
          )}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {section.fields.map((field) => (
              <SettingInput
                key={field.key}
                field={field}
                value={form.values[field.key]}
                onChange={(value) => change({ values: { ...form.values, [field.key]: value } })}
              />
            ))}
          </div>
          {section.title === 'Vente de marchandises' && (
            <label className={`${cardClass} flex cursor-pointer items-start gap-3 p-3`}>
              <input
                type="checkbox"
                checked={form.withholding}
                onChange={(event) => change({ withholding: event.target.checked })}
                className="mt-1 size-5 accent-stone-900 dark:accent-stone-100"
              />
              <span>
                <span className="font-semibold">Versement libératoire de l'impôt</span>
                <span className="block text-sm text-stone-600 dark:text-stone-400">
                  Activé : l'impôt est prélevé avec les cotisations et compté dans le net. Désactivé :
                  le net s'affiche « hors impôt sur le revenu ».
                </span>
              </span>
            </label>
          )}
        </section>
      ))}

      <section className="space-y-3">
        <SectionTitle>Déclaration URSSAF</SectionTitle>
        <Field label="Périodicité">
          <select
            value={form.frequency}
            onChange={(event) =>
              change({ frequency: event.target.value as Settings['urssaf_frequency'] })
            }
            className={inputClass}
          >
            <option value="mensuelle">Mensuelle</option>
            <option value="trimestrielle">Trimestrielle</option>
          </select>
        </Field>
      </section>

      <p className="text-sm text-stone-600 dark:text-stone-400">
        Les ventes déjà enregistrées gardent les taux en vigueur le jour de la vente : modifier les
        réglages ne recalcule pas l'historique.
      </p>
      <ErrorText error={error} />
      {saved && (
        <p role="status" className="text-sm font-semibold text-emerald-700 dark:text-emerald-400">
          Réglages enregistrés.
        </p>
      )}
      <Button type="submit" disabled={update.isPending} className="w-full">
        {update.isPending ? 'Enregistrement…' : 'Enregistrer les réglages'}
      </Button>
    </form>
  )
}

export function SettingsPage() {
  const settings = useSettings()

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="text-3xl font-extrabold tracking-tight">Réglages</h1>
      <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
        Taux, seuils et alertes. Vérifie les taux sur ton espace URSSAF.
      </p>
      <div className="mt-6">
        {settings.isPending && <p className="text-stone-500">Chargement…</p>}
        <ErrorText error={settings.error} />
        {settings.data && <SettingsForm settings={settings.data} />}
      </div>
    </div>
  )
}
