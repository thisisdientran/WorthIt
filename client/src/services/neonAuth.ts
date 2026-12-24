import { createAuthClient } from '@neon/auth'
import { SupabaseAuthAdapter } from '@neon/auth/vanilla'

const authUrl = import.meta.env.VITE_NEON_AUTH_URL as string | undefined

export const isNeonAuthConfigured = Boolean(authUrl)
export const neonAuth = isNeonAuthConfigured
  ? createAuthClient(authUrl!, { adapter: SupabaseAuthAdapter() })
  : null

export type NeonSession = NonNullable<Awaited<ReturnType<NonNullable<typeof neonAuth>['getSession']>>['data']['session']>
export type NeonUser = NeonSession['user']
