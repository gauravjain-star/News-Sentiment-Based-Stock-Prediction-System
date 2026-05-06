import {useEffect,useState} from 'react'
import api from '../api'
export default function WatchlistManager({onClose}){
  const [tickers,setTickers]=useState([])
  const [input,setInput]=useState('')
  useEffect(()=>{api.get('/stocks/watchlist').then(r=>setTickers(r.data.tickers||[]))},[])
  const add=()=>{const t=input.trim().toUpperCase();if(!t||tickers.includes(t))return;setTickers([...tickers,t]);setInput('')}
  const save=async()=>{await api.put('/stocks/watchlist',{tickers});onClose()}
  return <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4'>
    <div className='w-full max-w-lg rounded-2xl border border-slate-800 bg-[#0a142b] p-5 text-slate-200'>
      <h3 className='mb-3 text-xl font-semibold text-slate-100'>Watchlist</h3>
      <div className='mb-3 flex gap-2'>
        <input value={input} onChange={e=>setInput(e.target.value)} placeholder='Add ticker (e.g., AAPL)' className='flex-1 rounded-lg border border-slate-700 bg-[#101a31] p-2.5 text-slate-100 placeholder:text-slate-500'/>
        <button onClick={add} className='rounded-lg bg-gradient-to-r from-blue-500 to-violet-500 px-4 font-medium text-white'>Add</button>
      </div>
      <div className='mb-4 flex min-h-12 flex-wrap gap-2'>
        {tickers.map(t=><span key={t} className='rounded-full border border-blue-700/40 bg-blue-900/20 px-3 py-1 text-sm text-blue-300'>{t}</span>)}
      </div>
      <div className='flex justify-end gap-2'>
        <button onClick={onClose} className='rounded-lg border border-slate-700 px-4 py-2 text-slate-200'>Cancel</button>
        <button onClick={save} className='rounded-lg bg-gradient-to-r from-blue-500 to-violet-500 px-4 py-2 font-medium text-white'>Save</button>
      </div>
    </div>
  </div>
}
