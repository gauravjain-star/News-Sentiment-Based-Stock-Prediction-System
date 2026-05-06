export default function TradePanel({trade}){
  if(!trade||trade.direction==='NO TRADE')return <p className='text-sm text-slate-400'>Hold - monitor for breakout</p>
  return <p className='text-sm text-slate-400'>{trade.direction} - entry {trade.entry_price}, target {trade.target_price}, stop {trade.stop_loss}</p>
}
