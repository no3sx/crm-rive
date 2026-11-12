// Libellés français des listes de valeurs de l'API.

import type { ExpenseType, ItemCategory, ItemCondition, ItemStatus } from '../api/items'

export const CATEGORY_LABELS: Record<ItemCategory, string> = {
  furniture: 'Mobilier',
  cards: 'Cartes',
  watch: 'Montre',
  other: 'Autre',
}

export const STATUS_LABELS: Record<ItemStatus, string> = {
  achete: 'Acheté',
  en_preparation: 'En préparation',
  chez_prestataire: 'Chez prestataire',
  en_vente: 'En vente',
  reserve: 'Réservé',
  vendu: 'Vendu',
}

export const CONDITION_LABELS: Record<ItemCondition, string> = {
  neuf: 'Neuf',
  tres_bon: 'Très bon',
  bon: 'Bon',
  a_nettoyer: 'À nettoyer',
  a_retapisser: 'À retapisser',
  a_reviser: 'À réviser',
}

export const EXPENSE_LABELS: Record<ExpenseType, string> = {
  transport: 'Transport',
  nettoyage: 'Nettoyage',
  tapissier: 'Tapissier',
  revision: 'Révision',
  authentification: 'Authentification',
  plateforme: 'Plateforme',
  autre: 'Autre',
}

/** Paires [valeur, libellé] dans l'ordre de déclaration, pour les listes déroulantes. */
export function options<K extends string>(labels: Record<K, string>): [K, string][] {
  return Object.entries(labels) as [K, string][]
}
