// Classes Tailwind partagées par les écrans.

export const inputClass =
  'h-12 w-full rounded-lg border border-stone-300 bg-white px-3 text-base outline-none focus:border-stone-900 focus:ring-2 focus:ring-stone-900/10 dark:border-stone-700 dark:bg-stone-900 dark:focus:border-stone-100 dark:focus:ring-stone-100/10'

export const textareaClass = inputClass.replace('h-12', 'min-h-24 py-2.5')

export const cardClass =
  'rounded-xl border border-stone-200 bg-white dark:border-stone-800 dark:bg-stone-900'
