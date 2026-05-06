import {createContext,useContext,useEffect,useState} from 'react'
import api from '../api'
const AuthContext=createContext(null)
export function AuthProvider({children}){const [user,setUser]=useState(null);const [loading,setLoading]=useState(true);useEffect(()=>{const t=localStorage.getItem('token');if(t){api.get('/auth/me').then(r=>setUser(r.data)).catch(()=>localStorage.removeItem('token')).finally(()=>setLoading(false))}else setLoading(false)},[]);const login=(d)=>{localStorage.setItem('token',d.access_token);setUser({id:d.user_id,email:d.email,full_name:d.full_name})};const logout=()=>{localStorage.removeItem('token');setUser(null)};return <AuthContext.Provider value={{user,login,logout,loading}}>{children}</AuthContext.Provider>}
export const useAuth=()=>useContext(AuthContext)
