import { useEffect, useMemo } from 'react'

/** Bouton d'ajout de photos : sur téléphone, propose l'appareil photo ou la photothèque. */
export function AddPhotosButton({
  onFiles,
  label,
  disabled,
}: {
  onFiles: (files: File[]) => void
  label: string
  disabled?: boolean
}) {
  return (
    <label
      className={`flex size-24 shrink-0 cursor-pointer flex-col items-center justify-center gap-1 rounded-lg border-2 border-dashed border-stone-300 text-center text-xs font-semibold text-stone-600 dark:border-stone-700 dark:text-stone-400 ${
        disabled ? 'pointer-events-none opacity-60' : ''
      }`}
    >
      <svg viewBox="0 0 24 24" className="size-6" fill="none" stroke="currentColor" strokeWidth="2">
        <path d="M12 5v14M5 12h14" strokeLinecap="round" />
      </svg>
      {label}
      <input
        type="file"
        accept="image/*"
        multiple
        className="sr-only"
        disabled={disabled}
        onChange={(event) => {
          const files = Array.from(event.target.files ?? [])
          // Remise à zéro : choisir deux fois le même fichier doit redéclencher l'ajout.
          event.target.value = ''
          if (files.length > 0) onFiles(files)
        }}
      />
    </label>
  )
}

/** Photos choisies avant l'enregistrement de la pièce (pas encore envoyées). */
export function PhotoPicker({
  files,
  onChange,
}: {
  files: File[]
  onChange: (files: File[]) => void
}) {
  const previews = useMemo(() => files.map((file) => URL.createObjectURL(file)), [files])
  useEffect(() => () => previews.forEach((url) => URL.revokeObjectURL(url)), [previews])

  return (
    <div className="-mx-4 flex gap-2 overflow-x-auto px-4">
      <AddPhotosButton label="Photo" onFiles={(added) => onChange([...files, ...added])} />
      {previews.map((url, index) => (
        <div key={url} className="relative size-24 shrink-0">
          <img src={url} alt="" className="size-full rounded-lg object-cover" />
          <button
            type="button"
            aria-label="Retirer cette photo"
            onClick={() => onChange(files.filter((_, position) => position !== index))}
            className="absolute top-1 right-1 flex size-7 items-center justify-center rounded-full bg-stone-900/80 text-sm font-bold text-white"
          >
            ✕
          </button>
        </div>
      ))}
    </div>
  )
}
