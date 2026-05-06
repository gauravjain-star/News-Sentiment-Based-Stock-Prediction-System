import {useEffect,useState} from 'react'
import {CartesianGrid,Line,LineChart,ResponsiveContainer,XAxis,YAxis} from 'recharts'
import api from '../api'
export default function ScoreChart({ticker}){
  const [data,setData]=useState([])
  useEffect(()=>{
    api.get(`/signals/${ticker}/history?weeks=8`).then(r=>setData(r.data.reverse().map(s=>({
      week:new Date(s.week_end).toLocaleDateString('en-US',{month:'numeric',day:'numeric'}),
      score:s.signal_score
    }))))
  },[ticker])
  return <div className='h-44'>
    <ResponsiveContainer>
      <LineChart data={data} margin={{top:8,right:4,left:-18,bottom:0}}>
        <CartesianGrid strokeDasharray='3 3' stroke='#22304f' />
        <XAxis dataKey='week' tick={{fill:'#64748b',fontSize:11}} axisLine={false} tickLine={false}/>
        <YAxis domain={[-100,100]} tick={{fill:'#64748b',fontSize:11}} axisLine={false} tickLine={false}/>
        <Line type='monotone' dataKey='score' stroke='#4ea1ff' strokeWidth={2.5} dot={false}/>
      </LineChart>
    </ResponsiveContainer>
  </div>
}
