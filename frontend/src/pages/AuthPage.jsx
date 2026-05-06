import {useState} from 'react'
import {useAuth} from '../context/AuthContext'
import api from '../api'
const VIEWS={HOME:'home',LOGIN:'login',SIGNUP:'signup',OTP:'otp'}

function Shell({children,onLogin,onSignup,onHome}){
  return <div className='min-h-screen bg-[#040b1c] text-slate-200'>
    <header className='border-b border-slate-800/80 bg-[#050d22]/80 backdrop-blur'>
      <div className='mx-auto flex h-16 max-w-6xl items-center justify-between px-6'>
        <button onClick={onHome} className='text-lg font-semibold text-blue-400'>SignalForge</button>
        <div className='flex items-center gap-3 text-sm'>
          <button onClick={onLogin} className='rounded-md px-4 py-2 text-slate-100 hover:bg-slate-800/70'>Login</button>
          <button onClick={onSignup} className='rounded-md bg-gradient-to-r from-blue-500 to-violet-500 px-4 py-2 font-medium text-white shadow-lg shadow-violet-700/20'>Sign Up</button>
        </div>
      </div>
    </header>
    {children}
    <footer className='border-t border-slate-800/70 py-6 text-center text-xs text-slate-500'>© 2026 SignalForge. All rights reserved.</footer>
  </div>
}

function AuthCard({title,children}){
  return <div className='mx-auto w-full max-w-md rounded-2xl border border-slate-800/70 bg-[#0b1326]/95 p-8 shadow-2xl shadow-black/20'>
    <h1 className='mb-8 text-4xl font-bold tracking-tight text-slate-100'>{title}</h1>
    {children}
  </div>
}

const inputClass='w-full rounded-lg border border-slate-800 bg-[#151f34] px-4 py-3 text-slate-100 placeholder:text-slate-500 focus:border-blue-500 focus:outline-none'
const actionClass='w-full rounded-lg bg-gradient-to-r from-blue-500 to-violet-500 px-4 py-3 font-medium text-white transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-70'

export default function AuthPage(){
  const {login}=useAuth()
  const [view,setView]=useState(VIEWS.HOME)
  const [form,setForm]=useState({email:'',password:'',full_name:'',otp:'',confirm_password:''})
  const [pendingEmail,setPendingEmail]=useState('')
  const [error,setError]=useState('')
  const [loading,setLoading]=useState(false)
  const set=k=>e=>setForm(f=>({...f,[k]:e.target.value}))

  async function handleLogin(e){
    e.preventDefault()
    setLoading(true)
    setError('')
    try{
      const {data}=await api.post('/auth/login',{email:form.email,password:form.password})
      login(data)
    }catch(err){
      setError(err.response?.data?.detail||'Login failed')
    }finally{
      setLoading(false)
    }
  }

  async function handleSignup(e){
    e.preventDefault()
    if(form.password!==form.confirm_password){
      setError('Passwords do not match')
      return
    }
    setLoading(true)
    setError('')
    try{
      await api.post('/auth/signup',{email:form.email,password:form.password,full_name:form.full_name})
      setPendingEmail(form.email)
      setView(VIEWS.OTP)
    }catch(err){
      setError(err.response?.data?.detail||'Signup failed')
    }finally{
      setLoading(false)
    }
  }

  async function handleVerifyOtp(e){
    e.preventDefault()
    setLoading(true)
    setError('')
    try{
      const {data}=await api.post('/auth/verify-otp',{email:pendingEmail,otp:form.otp})
      login(data)
    }catch(err){
      setError(err.response?.data?.detail||'OTP failed')
    }finally{
      setLoading(false)
    }
  }

  return <Shell
    onHome={()=>{setError('');setView(VIEWS.HOME)}}
    onLogin={()=>{setError('');setView(VIEWS.LOGIN)}}
    onSignup={()=>{setError('');setView(VIEWS.SIGNUP)}}
  >
    {view===VIEWS.HOME&&<main className='mx-auto max-w-6xl px-6 pb-16 pt-16'>
      <section className='text-center'>
        <div className='mb-6 inline-flex items-center rounded-full border border-slate-700 bg-slate-900/70 px-4 py-1 text-xs text-slate-300'>Quantitative Backtesting Platform</div>
        <h1 className='text-6xl font-extrabold tracking-tight text-slate-50'>Signal<span className='bg-gradient-to-r from-blue-400 to-violet-500 bg-clip-text text-transparent'>Forge</span></h1>
        <p className='mt-4 text-2xl text-slate-300'>Forge signals. Backtest with confidence.</p>
        <p className='mx-auto mt-4 max-w-2xl text-sm text-slate-500'>A quantitative backtesting platform combining news sentiment and market data to evaluate trading strategies.</p>
        <div className='mt-8 flex justify-center gap-4'>
          <button onClick={()=>{setError('');setView(VIEWS.SIGNUP)}} className='rounded-lg bg-gradient-to-r from-blue-500 to-violet-500 px-6 py-3 text-sm font-medium text-white'>Get Started</button>
          <button onClick={()=>{setError('');setView(VIEWS.LOGIN)}} className='rounded-lg border border-slate-700 px-6 py-3 text-sm font-medium text-slate-100'>Login</button>
        </div>
      </section>

      <section className='mt-24'>
        <h2 className='text-center text-4xl font-bold text-slate-100'>Powerful <span className='text-blue-400'>Features</span></h2>
        <p className='mt-3 text-center text-sm text-slate-500'>Everything you need to research, build, and validate quantitative trading strategies.</p>
        <div className='mt-8 grid gap-4 md:grid-cols-3'>
          {[
            ['News Sentiment Analysis','Harness NLP-driven sentiment scoring from global news feeds to identify market-moving events.'],
            ['Gamma Exposure (GEX) Insights','Visualize dealer gamma positioning to anticipate volatility regimes and key support/resistance levels.'],
            ['Weekly Backtesting Engine','Run systematic backtests across multiple timeframes with realistic slippage, commission, and fill modeling.']
          ].map(([title,body])=><article key={title} className='rounded-xl border border-slate-800 bg-[#0a142b] p-6'>
            <h3 className='mb-2 text-lg font-semibold text-slate-100'>{title}</h3>
            <p className='text-sm text-slate-400'>{body}</p>
          </article>)}
        </div>
      </section>

      <section className='mt-24'>
        <h2 className='text-center text-4xl font-bold text-slate-100'>How It Works</h2>
        <p className='mt-3 text-center text-sm text-slate-500'>Three simple steps from raw data to actionable insights.</p>
        <div className='mt-10 grid gap-8 md:grid-cols-3'>
          {[
            ['Step #1','Fetch market & sentiment data','Aggregate price feeds, options flow, and news sentiment into a unified signal pipeline.'],
            ['Step #2','Generate trading signals','Apply quantitative models to produce actionable long/short signals with confidence scores.'],
            ['Step #3','Simulate trades & analyze performance','Execute paper trades against historical data and measure Sharpe, drawdown, and P/L metrics.']
          ].map(([step,title,body])=><article key={step} className='text-center'>
            <div className='mb-4 text-xs uppercase tracking-[0.2em] text-blue-400'>{step}</div>
            <h3 className='text-lg font-semibold text-slate-100'>{title}</h3>
            <p className='mt-2 text-sm text-slate-400'>{body}</p>
          </article>)}
        </div>
      </section>
    </main>}

    {view===VIEWS.LOGIN&&<main className='mx-auto flex max-w-6xl items-center justify-center px-6 py-20'>
      <AuthCard title='Welcome back to SignalForge'>
        {error&&<p className='mb-4 rounded-md border border-red-900/40 bg-red-950/20 px-3 py-2 text-sm text-red-300'>{error}</p>}
        <form onSubmit={handleLogin} className='space-y-4'>
          <input className={inputClass} placeholder='you@example.com' type='email' value={form.email} onChange={set('email')} required/>
          <input className={inputClass} placeholder='Password' type='password' value={form.password} onChange={set('password')} required/>
          <button disabled={loading} className={actionClass}>{loading?'Loading...':'Login'}</button>
        </form>
        <p className='mt-6 text-center text-sm text-slate-400'>Don&apos;t have an account? <button onClick={()=>{setError('');setView(VIEWS.SIGNUP)}} className='text-blue-400 hover:text-blue-300'>Sign up</button></p>
      </AuthCard>
    </main>}

    {view===VIEWS.SIGNUP&&<main className='mx-auto flex max-w-6xl items-center justify-center px-6 py-20'>
      <AuthCard title='Create your SignalForge account'>
        {error&&<p className='mb-4 rounded-md border border-red-900/40 bg-red-950/20 px-3 py-2 text-sm text-red-300'>{error}</p>}
        <form onSubmit={handleSignup} className='space-y-4'>
          <input className={inputClass} placeholder='John Doe' value={form.full_name} onChange={set('full_name')} required/>
          <input className={inputClass} placeholder='you@example.com' type='email' value={form.email} onChange={set('email')} required/>
          <input className={inputClass} placeholder='Password' type='password' minLength={8} value={form.password} onChange={set('password')} required/>
          <input className={inputClass} placeholder='Confirm Password' type='password' value={form.confirm_password} onChange={set('confirm_password')} required/>
          <button disabled={loading} className={actionClass}>{loading?'Loading...':'Create Account'}</button>
        </form>
        <p className='mt-6 text-center text-sm text-slate-400'>Already have an account? <button onClick={()=>{setError('');setView(VIEWS.LOGIN)}} className='text-blue-400 hover:text-blue-300'>Login</button></p>
      </AuthCard>
    </main>}

    {view===VIEWS.OTP&&<main className='mx-auto flex max-w-6xl items-center justify-center px-6 py-20'>
      <AuthCard title='Verify your account'>
        {error&&<p className='mb-4 rounded-md border border-red-900/40 bg-red-950/20 px-3 py-2 text-sm text-red-300'>{error}</p>}
        <p className='mb-4 text-sm text-slate-400'>Enter the OTP sent to <span className='font-semibold text-slate-200'>{pendingEmail}</span>.</p>
        <form onSubmit={handleVerifyOtp} className='space-y-4'>
          <input className={inputClass+' text-center tracking-[0.2em]'} placeholder='OTP' value={form.otp} onChange={set('otp')} required/>
          <button disabled={loading} className={actionClass}>{loading?'Loading...':'Verify OTP'}</button>
        </form>
        <p className='mt-6 text-center text-sm text-slate-400'>Wrong account? <button onClick={()=>{setError('');setView(VIEWS.SIGNUP)}} className='text-blue-400 hover:text-blue-300'>Go back</button></p>
      </AuthCard>
    </main>}
  </Shell>
}
