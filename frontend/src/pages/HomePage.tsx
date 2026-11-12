import { useMe } from '../api/auth'

/** Page d'accueil provisoire : le tableau de bord arrive à l'étape 6. */
export function HomePage() {
  const me = useMe()

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Tableau de bord</h1>
      <div className="mt-4 rounded-xl border border-stone-200 bg-white p-4 dark:border-stone-800 dark:bg-stone-900">
        {me.isPending && <p className="text-stone-500">Chargement…</p>}
        {me.isError && (
          <p role="alert" className="text-red-700 dark:text-red-400">
            {me.error.message}
          </p>
        )}
        {me.data && (
          <p>
            Connecté en tant que <span className="font-medium">{me.data.email}</span>.
          </p>
        )}
        <p className="mt-2 text-sm text-stone-600 dark:text-stone-400">
          Le socle est en place. Le stock, les ventes et les indicateurs arrivent aux prochaines
          étapes.
        </p>
      </div>
    </>
  )
}
