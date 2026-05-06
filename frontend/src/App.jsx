import {BrowserRouter,Routes,Route,Navigate} from 'react-router-dom'
import {AuthProvider,useAuth} from './context/AuthContext'
import AuthPage from './pages/AuthPage'
import Dashboard from './pages/Dashboard'
import PipelineRunPage from './pages/PipelineRunPage'
function ProtectedRoute({children}){const {user,loading}=useAuth();if(loading) return <div>Loading...</div>;return user?children:<Navigate to='/' replace/>}
function PublicRoute({children}){const {user,loading}=useAuth();if(loading) return <div>Loading...</div>;return user?<Navigate to='/dashboard' replace/>:children}
export default function App(){return <AuthProvider><BrowserRouter><Routes><Route path='/' element={<PublicRoute><AuthPage/></PublicRoute>} /><Route path='/dashboard' element={<ProtectedRoute><Dashboard/></ProtectedRoute>} /><Route path='/pipeline-run' element={<ProtectedRoute><PipelineRunPage/></ProtectedRoute>} /></Routes></BrowserRouter></AuthProvider>}
