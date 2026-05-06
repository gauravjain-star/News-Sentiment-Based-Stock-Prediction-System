import {useEffect,useMemo,useState} from 'react'
import {useNavigate} from 'react-router-dom'
import api from '../api'

function StatusPill({status}){
  const styles=status==='completed'
    ?'border-emerald-700/40 bg-emerald-900/20 text-emerald-300'
    :status==='failed'
      ?'border-red-700/40 bg-red-900/20 text-red-300'
      :'border-blue-700/40 bg-blue-900/20 text-blue-300'
  return <span className={`rounded-full border px-3 py-1 text-xs font-medium uppercase tracking-[0.1em] ${styles}`}>{status}</span>
}

function toneStyles(tone){
  if(tone==='success') return 'border-emerald-700/40 bg-emerald-900/10'
  if(tone==='warning') return 'border-amber-700/40 bg-amber-900/10'
  if(tone==='action') return 'border-blue-700/40 bg-blue-900/10'
  return 'border-slate-700 bg-[#0b1830]'
}

export default function PipelineRunPage(){
  const navigate=useNavigate()
  const [runId,setRunId]=useState('')
  const [run,setRun]=useState(null)
  const [error,setError]=useState('')

  useEffect(()=>{
    const start=async()=>{
      try{
        const {data}=await api.post('/pipeline/backtest/start')
        setRunId(data.run_id)
      }catch(e){
        setError(e.response?.data?.detail||'Could not start pipeline')
      }
    }
    start()
  },[])

  useEffect(()=>{
    if(!runId)return
    const poll=async()=>{
      try{
        const {data}=await api.get(`/pipeline/backtest/${runId}`)
        setRun(data)
      }catch(e){
        setError(e.response?.data?.detail||'Could not fetch pipeline status')
      }
    }
    poll()
    const timer=setInterval(poll,1000)
    return ()=>clearInterval(timer)
  },[runId])

  const logs=useMemo(()=>run?.logs||[],[run])
  const decisionEvents=run?.decision_events||[]
  const summary=run?.summary_text||''
  const trades=run?.trades||[]

  return <div className='min-h-screen bg-[#040b1c] text-slate-200'>
    <header className='border-b border-slate-800/80 bg-[#050d22]/80'>
      <div className='mx-auto flex h-16 max-w-[1400px] items-center justify-between px-6'>
        <button onClick={()=>navigate('/dashboard')} className='text-xl font-semibold text-blue-400'>SignalForge</button>
        <button onClick={()=>navigate('/dashboard')} className='rounded-lg border border-slate-700 bg-[#0a1429] px-4 py-2 text-sm'>Back to Dashboard</button>
      </div>
    </header>

    <main className='mx-auto max-w-[1400px] space-y-6 px-6 pb-8 pt-7'>
      <section className='rounded-2xl border border-slate-800 bg-[#0a142b] p-5'>
        <div className='mb-3 flex items-center justify-between gap-3'>
          <h1 className='text-3xl font-semibold text-slate-100'>Pipeline Runner</h1>
          <StatusPill status={run?.status||'running'} />
        </div>
        <p className='text-sm text-slate-400'>Track live pipeline activity and review generated trade insights in real time.</p>
        {run?.error&&<p className='mt-3 rounded-lg border border-red-900/40 bg-red-950/20 px-3 py-2 text-sm text-red-300'>{run.error}</p>}
        {error&&<p className='mt-3 rounded-lg border border-red-900/40 bg-red-950/20 px-3 py-2 text-sm text-red-300'>{error}</p>}
      </section>

      <section className='rounded-2xl border border-slate-800 bg-[#0a142b] p-5'>
        <h2 className='mb-3 text-lg font-semibold text-slate-100'>Pipeline Activity</h2>
        <div className='space-y-2 rounded-lg border border-slate-800 bg-[#071022] p-3'>
          {decisionEvents.length===0&&<div className='rounded-lg border border-slate-800 bg-[#0b1830] px-3 py-2 text-sm text-slate-400'>{logs.length===0?'Initializing pipeline...':'Preparing trade decisions...'}</div>}
          {decisionEvents.map((event,idx)=><div key={`${idx}-${event.title}`} className={`rounded-lg border px-3 py-2 ${toneStyles(event.tone)}`}>
            <div className='text-sm font-semibold text-slate-100'>{event.title}</div>
            <div className='text-xs text-slate-300'>{event.detail}</div>
          </div>)}
        </div>
      </section>

      <section className='rounded-2xl border border-slate-800 bg-[#0a142b] p-5'>
        <h2 className='mb-3 text-lg font-semibold text-slate-100'>Weekly Summary</h2>
        <pre className='overflow-auto whitespace-pre-wrap rounded-lg border border-slate-800 bg-[#071022] p-4 text-sm text-slate-300'>{summary||'Summary will appear when run finishes.'}</pre>
      </section>

      <section className='rounded-2xl border border-slate-800 bg-[#0a142b] p-5'>
        <h2 className='mb-3 text-lg font-semibold text-slate-100'>Executed Trades</h2>
        <div className='overflow-auto rounded-lg border border-slate-800'>
          <table className='min-w-full text-left text-xs'>
            <thead className='bg-[#101b32] text-slate-300'>
              <tr>
                <th className='px-3 py-2'>Ticker</th>
                <th className='px-3 py-2'>Sentiment</th>
                <th className='px-3 py-2'>Entry</th>
                <th className='px-3 py-2'>Exit</th>
                <th className='px-3 py-2'>PnL %</th>
                <th className='px-3 py-2'>PnL Amount</th>
                <th className='px-3 py-2'>Exit Reason</th>
              </tr>
            </thead>
            <tbody className='divide-y divide-slate-800 bg-[#071022] text-slate-200'>
              {trades.length===0&&<tr><td colSpan={7} className='px-3 py-4 text-slate-500'>Trades will appear when run finishes.</td></tr>}
              {trades.map((row,idx)=><tr key={`${row.ticker}-${idx}`}>
                <td className='px-3 py-2'>{row.ticker}</td>
                <td className='px-3 py-2'>{row.sentiment_score}</td>
                <td className='px-3 py-2'>{row.entry_price}</td>
                <td className='px-3 py-2'>{row.exit_price}</td>
                <td className='px-3 py-2'>{row.pnl_pct}</td>
                <td className='px-3 py-2'>{row.pnl_amt}</td>
                <td className='px-3 py-2'>{row.exit_reason}</td>
              </tr>)}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  </div>
}
