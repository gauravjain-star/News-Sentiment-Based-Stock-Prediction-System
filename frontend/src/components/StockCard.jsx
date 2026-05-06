import NewsTimeline from './NewsTimeline'
import ScoreChart from './ScoreChart'
import SignalBadge from './SignalBadge'
import TradePanel from './TradePanel'
export default function StockCard({signal}){
  const score=Number(signal.signal_score||0)
  const scoreColor=score>0?'text-emerald-400':score<0?'text-red-400':'text-slate-200'
  const signedScore=score>0?`+${score.toFixed(2)}`:score.toFixed(2)
  return <article className='rounded-2xl border border-slate-800 bg-[#0a142b] p-5 shadow-[0_0_0_1px_rgba(59,130,246,0.04)]'>
    <div className='mb-3 flex items-start justify-between gap-3'>
      <div>
        <h3 className='text-3xl font-semibold tracking-tight text-slate-100'>{signal.ticker}</h3>
        <TradePanel trade={signal.trade}/>
      </div>
      <SignalBadge label={signal.signal_label} confidence={signal.confidence}/>
    </div>

    <div className='mb-2 text-xs uppercase tracking-[0.12em] text-slate-500'>Score</div>
    <div className={`mb-2 text-5xl font-bold leading-none ${scoreColor}`}>{signedScore}</div>
    <ScoreChart ticker={signal.ticker}/>
    <NewsTimeline ticker={signal.ticker}/>
  </article>
}
