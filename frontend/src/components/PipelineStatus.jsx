export default function PipelineStatus({onClick}){
  return <button onClick={onClick} className='rounded-lg bg-gradient-to-r from-blue-500 to-blue-400 px-4 py-2 text-sm font-medium text-white shadow-lg shadow-blue-900/30 transition hover:opacity-95'>Run Pipeline</button>
}
