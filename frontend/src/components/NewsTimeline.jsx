import {useEffect,useState} from 'react'
import api from '../api'
export default function NewsTimeline({ticker}){
  const [articles,setArticles]=useState([])
  useEffect(()=>{api.get(`/signals/${ticker}/news?days=7`).then(r=>setArticles(r.data.slice(0,5)))},[ticker])
  return <div>
    <h4 className='mb-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-400'>Latest News</h4>
    <div className='space-y-1.5'>
      {articles.map(a=><a key={a.id} href={a.url} target='_blank' rel='noreferrer' className='block truncate text-sm text-slate-200 transition hover:text-blue-300'>{a.title}</a>)}
    </div>
  </div>
}
