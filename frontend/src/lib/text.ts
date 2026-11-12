/**
 * Empêche un montant d'être coupé en fin de ligne dans un message de l'API :
 * « 21 071,78 € » reste d'un seul tenant.
 */
export function keepAmountsTogether(text: string): string {
  return text.replace(/(\d) (?=\d)/g, '$1\u202f').replace(/ (?=[€%])/g, '\u00a0')
}
