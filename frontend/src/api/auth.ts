import { useQuery } from '@tanstack/react-query'
import { setToken } from '../lib/token'
import { apiFetch } from './client'

export type User = {
  id: number
  email: string
}

export async function login(email: string, password: string): Promise<void> {
  const { access_token } = await apiFetch<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  setToken(access_token)
}

export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: () => apiFetch<User>('/auth/me'),
  })
}
