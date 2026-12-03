import {useEffect,useState} from 'react';
import {Routes,Route,Navigate,useNavigate} from 'react-router-dom';
import Landing from './pages/Landing';
import Auth from './pages/Auth';
import Dashboard from './pages/Dashboard';
import api from './services/api';
export default function App(){
 const [user,setUser]=useState(null),[checking,setChecking]=useState(true),nav=useNavigate();
 useEffect(()=>{const token=localStorage.getItem('airlytics_token'); if(!token){setChecking(false);return;} api.get('/auth/me').then(r=>setUser(r.data)).catch(()=>localStorage.removeItem('airlytics_token')).finally(()=>setChecking(false));},[]);
 const onAuth=(data)=>{localStorage.setItem('airlytics_token',data.access_token);setUser(data.user);nav('/dashboard');};
 const logout=()=>{localStorage.removeItem('airlytics_token');setUser(null);nav('/');};
 if(checking)return <div className="loading-screen"> <span className="brand-mark">A</span> Preparing your dashboard…</div>;
 return <Routes><Route path="/" element={<Landing user={user}/>}/><Route path="/login" element={user?<Navigate to="/dashboard"/>:<Auth onAuth={onAuth} mode="login"/>}/><Route path="/signup" element={user?<Navigate to="/dashboard"/>:<Auth onAuth={onAuth} mode="signup"/>}/><Route path="/dashboard" element={user?<Dashboard user={user} onLogout={logout}/>:<Navigate to="/login"/>}/><Route path="*" element={<Navigate to="/"/>}/></Routes>;
}
