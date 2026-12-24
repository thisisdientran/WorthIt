import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { isNeonAuthConfigured, neonAuth, type NeonSession, type NeonUser } from '../services/neonAuth'

interface AuthContextValue {
  user: NeonUser | null
  session: NeonSession | null
  loading: boolean
  configured: boolean
  signIn: (email: string, password: string) => Promise<void>
  signUp: (email: string, password: string) => Promise<boolean>
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<NeonSession | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!neonAuth) { setLoading(false); return }
    neonAuth.getSession().then(({ data }) => { setSession(data.session); setLoading(false) })
    const { data: listener } = neonAuth.onAuthStateChange((_event, nextSession) => setSession(nextSession))
    return () => listener.subscription.unsubscribe()
  }, [])

  const value = useMemo<AuthContextValue>(() => ({
    user: session?.user ?? null,
    session,
    loading,
    configured: isNeonAuthConfigured,
    signIn: async (email, password) => {
      if (!neonAuth) throw new Error('Neon Auth is not configured.')
      const { error } = await neonAuth.signInWithPassword({ email, password })
      if (error) throw error
    },
    signUp: async (email, password) => {
      if (!neonAuth) throw new Error('Neon Auth is not configured.')
      const { data, error } = await neonAuth.signUp({ email, password })
      if (error) throw error
      return !data.session
    },
    signOut: async () => {
      if (!neonAuth) return
      const { error } = await neonAuth.signOut()
      if (error) throw error
    },
  }), [loading, session])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
