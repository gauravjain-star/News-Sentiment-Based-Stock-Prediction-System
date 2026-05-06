export default function SignalBadge({label,confidence}){
  const c=label==='Bullish'
    ?'text-emerald-300 bg-emerald-900/20 border-emerald-700/40'
    :label==='Bearish'
      ?'text-red-300 bg-red-900/20 border-red-700/40'
      :'text-blue-300 bg-blue-900/20 border-blue-700/40'
  return <span className={`rounded-full border px-3 py-1 text-xs font-medium ${c}`}>{label} ({confidence})</span>
}
