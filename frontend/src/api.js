const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
async function request(path, options={}) {
  const res = await fetch(`${API}${path}`, {headers:{'Content-Type':'application/json'}, ...options});
  if (!res.ok) { const body = await res.json().catch(()=>({})); throw new Error(body.detail || `Request failed: ${res.status}`); }
  return res.json();
}
export const api = {
  health:()=>request('/health'),
  dashboard:()=>request('/dashboard'),
  cases:()=>request('/cases'),
  case:(id)=>request(`/cases/${id}`),
  drivers:()=>request('/drivers'),
  analysis:(id)=>request(`/cases/${id}/analysis`),
  explanation:(id)=>request(`/cases/${id}/explanation`),
  message:(id)=>request(`/cases/${id}/message`),
  history:(id)=>request(`/cases/${id}/history`),
  assistant:(id,question)=>request(`/cases/${id}/assistant`,{method:'POST',body:JSON.stringify({question})}),
  approval:(id,decision,note)=>request(`/cases/${id}/approval`,{method:'POST',body:JSON.stringify({decision,note})}),
  createCase:(data)=>request('/cases',{method:'POST',body:JSON.stringify(data)})
};
