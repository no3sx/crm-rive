// Affichage et saisie des montants. L'API parle en centimes ; aucun calcul métier ici.

const wholeEuros = new Intl.NumberFormat('fr-FR', {
  style: 'currency',
  currency: 'EUR',
  maximumFractionDigits: 0,
})
const eurosAndCents = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })

/** 140000 → « 1 400 € » ; 140050 → « 1 400,50 € ». */
export function formatCents(cents: number): string {
  return (cents % 100 === 0 ? wholeEuros : eurosAndCents).format(cents / 100)
}

/** Texte saisi (« 1 400,50 », « 1400.5 ») → centimes. null si vide ou illisible. */
export function parseEuros(input: string): number | null {
  const cleaned = input.replace(/[\s  €]/g, '').replace(',', '.')
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null
  const [whole, decimals = ''] = cleaned.split('.')
  return Number(whole) * 100 + Number(decimals.padEnd(2, '0'))
}

/** Centimes → texte modifiable dans un champ (« 1400 » ou « 1400,50 »). */
export function centsToInput(cents: number | null | undefined): string {
  if (cents == null) return ''
  const whole = Math.floor(cents / 100)
  const rest = cents % 100
  return rest === 0 ? String(whole) : `${whole},${String(rest).padStart(2, '0')}`
}

const percent = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 })

/** Points de base → pourcentage : 930 → « 9,3 % ». */
export function formatBasisPoints(basisPoints: number): string {
  return `${percent.format(basisPoints / 100)} %`
}
