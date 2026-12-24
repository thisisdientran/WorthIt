import { FormEvent, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, LockKeyhole, Sparkles } from 'lucide-react'
import { useAuth } from './AuthContext'

export function LoginPage() { return <AuthForm mode="login" /> }
export function RegisterPage() { return <AuthForm mode="register" /> }

function AuthForm({ mode }: { mode: 'login' | 'register' }) {
  const { signIn, signUp, configured } = useAuth()
  const navigate = useNavigate(); const location = useLocation()
  const [email, setEmail] = useState(''); const [password, setPassword] = useState(''); const [error, setError] = useState(''); const [message, setMessage] = useState(''); const [submitting, setSubmitting] = useState(false)
  const isLogin = mode === 'login'
  const submit = async (event: FormEvent) => { event.preventDefault(); setError(''); setMessage(''); setSubmitting(true); try { if (isLogin) { await signIn(email, password); navigate(location.state?.from?.pathname ?? '/assess') } else { const needsConfirmation = await signUp(email, password); setMessage(needsConfirmation ? 'Account created. Check your email to confirm your account before signing in.' : 'Account created successfully.'); if (!needsConfirmation) navigate('/assess') } } catch (reason) { setError(reason instanceof Error ? reason.message : 'Authentication failed.') } finally { setSubmitting(false) } }
  return <main className="auth-page"><div className="auth-card"><Link to="/" className="brand auth-brand"><span className="brand-mark"><Sparkles size={17} /></span><span>Worth<span className="brand-accent">It</span></span></Link><div className="eyebrow centered">{isLogin ? 'Welcome back' : 'Create your account'}</div><h1>{isLogin ? 'Sign in to WorthIt' : 'Start keeping track.'}</h1><p className="auth-copy">{isLogin ? 'Access your saved screen assessments and feedback.' : 'Save assessments and build a clearer picture of your devices.'}</p>{!configured && <div className="inline-error auth-alert"><AlertCircle size={16} /> Add VITE_NEON_AUTH_URL to client/.env.local first.</div>}{error && <div className="inline-error auth-alert"><AlertCircle size={16} /> {error}</div>}{message && <div className="auth-success">{message}</div>}<form onSubmit={submit}><label>Email<input type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label><label>Password<input type="password" autoComplete={isLogin ? 'current-password' : 'new-password'} minLength={6} required value={password} onChange={(event) => setPassword(event.target.value)} /></label><button className="button button-full" disabled={submitting || !configured}>{submitting ? 'Working…' : isLogin ? 'Sign in' : 'Create account'} <ArrowRight size={17} /></button></form><div className="auth-switch"><LockKeyhole size={14} /> {isLogin ? <>New to WorthIt? <Link to="/register">Create an account</Link></> : <>Already have an account? <Link to="/login">Sign in</Link></>}</div><Link to="/assess" className="auth-guest">Continue as a guest</Link></div></main>
}
