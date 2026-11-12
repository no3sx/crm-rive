import { useQueryClient } from '@tanstack/react-query'

/**
 * Après une modification, tout est rechargé : stock, ventes, tableau de bord, réglages.
 * Une vente ou un frais change des chiffres sur plusieurs écrans à la fois.
 */
export function useRefreshAll() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries()
}
