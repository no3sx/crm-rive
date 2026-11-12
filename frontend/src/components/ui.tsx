// Briques d'interface partagées : champs, boutons, messages.

import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { keepAmountsTogether } from '../lib/text'

export function Field({
  label,
  hint,
  children,
}: {
  label: string
  hint?: string
  children: ReactNode
}) {
  return (
    <label className="block">
      <span className="mb-1 flex items-baseline justify-between gap-2 text-sm font-medium">
        {label}
        {hint && <span className="font-normal text-stone-500">{hint}</span>}
      </span>
      {children}
    </label>
  )
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'danger'
}

const buttonVariants = {
  primary:
    'bg-stone-900 text-white hover:bg-stone-700 dark:bg-stone-100 dark:text-stone-900 dark:hover:bg-stone-300',
  secondary:
    'border border-stone-300 hover:bg-stone-100 dark:border-stone-700 dark:hover:bg-stone-800',
  danger:
    'border border-red-300 text-red-700 hover:bg-red-50 dark:border-red-900 dark:text-red-400 dark:hover:bg-red-950',
}

export function Button({ variant = 'primary', className = '', type, ...props }: ButtonProps) {
  return (
    <button
      type={type ?? 'button'}
      className={`h-12 rounded-lg px-4 font-semibold disabled:opacity-60 ${buttonVariants[variant]} ${className}`}
      {...props}
    />
  )
}

export function ErrorText({ error }: { error: unknown }) {
  if (!error) return null
  return (
    <p role="alert" className="text-sm text-red-700 dark:text-red-400">
      {keepAmountsTogether(error instanceof Error ? error.message : String(error))}
    </p>
  )
}

/** Titre de section en petites capitales, comme une étiquette. */
export function SectionTitle({ children }: { children: ReactNode }) {
  return (
    <h2 className="text-xs font-bold tracking-widest text-stone-500 uppercase dark:text-stone-400">
      {children}
    </h2>
  )
}

/** Puce de filtre : pleine quand elle est active. */
export function Chip({
  active,
  onClick,
  children,
}: {
  active: boolean
  onClick: () => void
  children: ReactNode
}) {
  return (
    <button
      type="button"
      aria-pressed={active}
      onClick={onClick}
      className={`h-10 shrink-0 rounded-full border px-4 text-sm font-semibold whitespace-nowrap ${
        active
          ? 'border-stone-900 bg-stone-900 text-white dark:border-stone-100 dark:bg-stone-100 dark:text-stone-900'
          : 'border-stone-300 text-stone-700 hover:bg-stone-100 dark:border-stone-700 dark:text-stone-300 dark:hover:bg-stone-800'
      }`}
    >
      {children}
    </button>
  )
}
