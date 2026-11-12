import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router'
import { login } from '../api/auth'
import { Logo } from '../components/Logo'
import { ThemeToggle } from '../components/ThemeToggle'
import { useToken } from '../lib/useToken'

const inputClass =
  'h-12 w-full rounded-lg border border-stone-300 bg-white px-3 text-base outline-none focus:border-stone-900 focus:ring-2 focus:ring-stone-900/10 dark:border-stone-700 dark:bg-stone-900 dark:focus:border-stone-100 dark:focus:ring-stone-100/10'

export function LoginPage() {
  const token = useToken()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const mutation = useMutation({
    mutationFn: () => login(email, password),
  })

  if (token) return <Navigate to="/" replace />

  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }

  return (
    <div className="flex min-h-dvh flex-col px-4 pt-[env(safe-area-inset-top)]">
      <div className="flex justify-end py-2">
        <ThemeToggle />
      </div>
      <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center pb-24">
        <h1 className="flex justify-center">
          <Logo className="size-24 rounded-2xl dark:ring-1 dark:ring-white/10" />
        </h1>
        <p className="mt-5 text-center text-sm text-stone-600 dark:text-stone-400">
          Connecte-toi pour gérer ton stock.
        </p>

        <form onSubmit={submit} className="mt-10 space-y-4">
          <label className="block">
            <span className="mb-1 block text-sm font-medium">E-mail</span>
            <input
              type="email"
              autoComplete="username"
              inputMode="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className={inputClass}
            />
          </label>
          <label className="block">
            <span className="mb-1 block text-sm font-medium">Mot de passe</span>
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className={inputClass}
            />
          </label>

          {mutation.isError && (
            <p role="alert" className="text-sm text-red-700 dark:text-red-400">
              {mutation.error.message}
            </p>
          )}

          <button
            type="submit"
            disabled={mutation.isPending}
            className="h-12 w-full rounded-lg bg-stone-900 font-medium text-white hover:bg-stone-700 disabled:opacity-60 dark:bg-stone-100 dark:text-stone-900 dark:hover:bg-stone-300"
          >
            {mutation.isPending ? 'Connexion…' : 'Se connecter'}
          </button>
        </form>
      </main>
    </div>
  )
}
