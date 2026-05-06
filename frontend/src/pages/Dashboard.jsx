import {useCallback,useEffect,useState} from 'react'
import {useNavigate} from 'react-router-dom'
import {useAuth} from '../context/AuthContext'
import api from '../api'
import PipelineStatus from '../components/PipelineStatus'
import StockCard from '../components/StockCard'
import WatchlistManager from '../components/WatchlistManager'

function StatCard({label,value,colorClass}){
  return <div className='min-w-[78px] rounded-xl border border-slate-800 bg-[#0b1429] px-4 py-3'>
    <div className='text-[10px] uppercase tracking-[0.12em] text-slate-500'>{label}</div>
    <div className={`mt-1 text-2xl font-semibold ${colorClass}`}>{value}</div>
  </div>
}

export default function Dashboard(){
  const {user,logout}=useAuth()
  const navigate=useNavigate()
  const [signals,setSignals]=useState([])
  const [show,setShow]=useState(false)

  const fetchSignals=useCallback(async()=>{
    try{
      const {data}=await api.get('/signals/weekly')
      setSignals(data)
    }catch{}
  },[])

  useEffect(()=>{fetchSignals()},[fetchSignals])

  const bullish=signals.filter(s=>s.signal_label==='Bullish').length
  const bearish=signals.filter(s=>s.signal_label==='Bearish').length

  return <div className='min-h-screen bg-[#040b1c] text-slate-200'>
    <header className='border-b border-slate-800/80 bg-[#050d22]/80'>
      <div className='mx-auto flex h-16 max-w-[1400px] items-center justify-between px-6'>
        <div className='text-xl font-semibold text-blue-400'>SignalForge</div>
        <div className='flex items-center gap-3'>
          <PipelineStatus onClick={()=>navigate('/pipeline-run')}/>
          <button onClick={()=>setShow(true)} className='rounded-lg border border-slate-700 bg-[#0a1429] px-4 py-2 text-sm font-medium text-slate-100'>Watchlist</button>
          <button onClick={logout} className='rounded-lg border border-red-900/40 bg-red-950/10 px-4 py-2 text-sm font-medium text-red-400'>Logout</button>
        </div>
      </div>
    </header>

    <main className='mx-auto max-w-[1400px] px-6 pb-8 pt-7'>
      <section className='mb-6 flex flex-wrap items-end justify-between gap-4'>
        <div>
          <p className='text-sm text-slate-400'>Welcome back</p>
          <h1 className='text-5xl font-semibold leading-tight text-slate-100'>Hello, <span className='text-blue-400'>{user?.full_name||'Trader'}</span></h1>
          <p className='mt-1 text-lg text-slate-400'>Live sentiment & signal overview for your watchlist.</p>
        </div>
        <div className='flex gap-3'>
          <StatCard label='Tracked' value={signals.length} colorClass='text-blue-400'/>
          <StatCard label='Bullish' value={bullish} colorClass='text-emerald-400'/>
          <StatCard label='Bearish' value={bearish} colorClass='text-red-400'/>
        </div>
      </section>

      <section className='grid gap-4 lg:grid-cols-2'>
        {signals.map(s=><StockCard key={s.id||s._id||s.ticker} signal={s}/>)}
      </section>
    </main>

    <footer className='border-t border-slate-800/70 py-4 text-center text-xs text-slate-500'>© 2026 SignalForge. All rights reserved.</footer>
    {show&&<WatchlistManager onClose={()=>{setShow(false);fetchSignals()}}/>}
  </div>
}
