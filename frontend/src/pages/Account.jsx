import { BellRing, ClipboardCheck, MapPin, Package, Plus, Save, UserRound } from 'lucide-react';
import { useEffect,useState } from 'react';
import { Link,useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import api,{endpointError} from '../services/api';
import {getUser} from '../services/auth';
import PrescriptionUploadForm from '../components/PrescriptionUploadForm';
import PrescriptionPreview from '../components/PrescriptionPreview';
const list=d=>d?.results||d||[];
export default function Account(){const[params,setParams]=useSearchParams();const[profile,setProfile]=useState(getUser()||{}),[orders,setOrders]=useState([]),[addresses,setAddresses]=useState([]),[prescriptions,setPrescriptions]=useState([]);const tab=params.get('tab')||'profile';const [loadError,setLoadError]=useState('');const load=(signal)=>Promise.all([api.get('/auth/me/',{signal}),api.get('/orders/',{signal}),api.get('/addresses/',{signal}),api.get('/prescriptions/',{signal})]).then(([u,o,a,p])=>{setLoadError('');setProfile(u.data);setOrders(list(o.data));setAddresses(list(a.data));setPrescriptions(list(p.data))}).catch(error=>{if(!signal?.aborted)setLoadError(endpointError(error))});useEffect(()=>{const controller=new AbortController();load(controller.signal);return ()=>controller.abort()},[]);const switchTab=x=>setParams({tab:x});const save=async e=>{e.preventDefault();try{const{data}=await api.patch('/auth/me/',profile);localStorage.setItem('hane_user',JSON.stringify(data));setProfile(data);toast.success('Profile saved')}catch(err){toast.error(endpointError(err))}};return <div className="wrap page account-page"><div className="account-head"><div><span className="eyebrow">MY HANE</span><h1>Welcome back, {profile.first_name||'there'}</h1><p>Manage your health shopping, orders, addresses, and prescriptions.</p></div><Link className="outline-btn" to="/shop">Continue shopping</Link></div><div className="account-layout"><aside className="account-nav">{[[UserRound,'profile','Profile'],[Package,'orders','Orders'],[MapPin,'addresses','Addresses'],[ClipboardCheck,'prescriptions','Prescriptions'],[BellRing,'refills','Refill reminders']].map(([Icon,key,label])=><button onClick={()=>switchTab(key)} className={tab===key?'active':''} key={key}><Icon/> {label}</button>)}</aside><section className="account-content">{loadError&&<div role="alert"><p>{loadError}</p><button type="button" className="outline-btn" onClick={()=>load()}>Retry account details</button></div>}{tab==='profile'&&<form className="profile-form" onSubmit={save}><h2>Profile details</h2><div className="two-input"><input value={profile.first_name||''} onChange={e=>setProfile({...profile,first_name:e.target.value})} placeholder="First name"/><input value={profile.last_name||''} onChange={e=>setProfile({...profile,last_name:e.target.value})} placeholder="Last name"/></div><input value={profile.email||''} disabled/><input value={profile.phone||''} onChange={e=>setProfile({...profile,phone:e.target.value})} placeholder="Phone"/><label className="check"><input type="checkbox" checked={profile.marketing_opt_in||false} onChange={e=>setProfile({...profile,marketing_opt_in:e.target.checked})}/> Send wellness updates and relevant offers</label><button className="primary-btn"><Save size={17}/> Save profile</button></form>}{tab==='orders'&&<OrderList orders={orders}/>} {tab==='addresses'&&<Addresses addresses={addresses} reload={load}/>} {tab==='prescriptions'&&<Prescriptions prescriptions={prescriptions} reload={load}/>} {tab==='refills'&&<div><h2>Smart refill reminders</h2><div className="info-card"><BellRing/><p>After you place recurring medicine orders, Hane Pharmacy can estimate a refill date based on past quantities. This screen will show your eligible refill reminders.</p></div><p className="muted">No refill reminders yet. Your completed orders will appear here when enough history is available.</p></div>}</section></div></div>}
function OrderList({ orders }) {
  return <div>
    <h2>Order history</h2>
    {!orders.length ?
      <div className="empty small"><Package/><p>No orders yet.</p><Link className="primary-btn" to="/shop">Shop now</Link></div> :
      <div className="order-list">{orders.map(order => {
        const paid = order.payment_status === 'paid' || order.payments?.some(payment => payment.status === 'success');
        const eligible = order.payment_method !== 'cash_on_delivery' && !paid && !['pending_rx', 'cancelled', 'delivered'].includes(order.status)
          && (!order.rx_approval_required || order.pharmacist_approved_at);
        return <article key={order.id}>
          <div><b>{order.order_number}</b><span>{new Date(order.created_at).toLocaleDateString()}</span></div>
          <div>{order.items.map(item => <span className="order-product" key={item.id}>{item.product_name} × {item.quantity}</span>)}</div>
          <div>
            <span className={`status ${order.status}`}>{order.status_display || order.status.replaceAll('_', ' ')}</span>
            {order.rx_approval_required && !order.pharmacist_approved_at && ['placed', 'pending_rx'].includes(order.status) &&
              <Link className="text-link" to={`/checkout?order=${order.id}`}>Check prescription review</Link>}
            <b>₹{Number(order.total_amount).toFixed(2)}</b>
            {order.payment_method === 'cash_on_delivery' && <small>{paid ? 'Cash collected' : 'Cash on delivery'}</small>}
            <Link className="text-link" to={`/track-order?order_id=${order.order_number}`}>Track</Link>
            {eligible && <Link className="outline-btn" to={`/checkout?order=${order.id}`}>Pay now</Link>}
          </div>
        </article>;
      })}</div>}
  </div>;
}
function Addresses({addresses,reload}){const[form,setForm]=useState(null);const save=async e=>{e.preventDefault();try{await api.post('/addresses/',form);toast.success('Address saved');setForm(null);reload()}catch(err){toast.error(endpointError(err))}};return <div><div className="title-action"><h2>Saved addresses</h2><button className="outline-btn" onClick={()=>setForm({label:'Home',full_name:'',phone:'',line1:'',line2:'',city:'',state:'',postal_code:'',country:'India'})}><Plus/> Add address</button></div>{form&&<form className="address-form" onSubmit={save}>{Object.entries(form).map(([k,v])=><input key={k} value={v} required={!['label','line2'].includes(k)} placeholder={k.replaceAll('_',' ')} onChange={e=>setForm({...form,[k]:e.target.value})}/>) }<button className="primary-btn">Save address</button></form>}<div className="address-cards">{addresses.map(a=><article key={a.id}><b>{a.label}</b><p>{a.full_name}<br/>{a.line1}<br/>{a.city}, {a.state} {a.postal_code}<br/>{a.phone}</p></article>)}</div></div>}
function Prescriptions({prescriptions,reload}) {
  return <div>
    <h2>Prescriptions</h2>
    <PrescriptionUploadForm onUploaded={() => reload()} redirectToCheckout={false}/>
    <div className="prescription-list">{prescriptions.map(prescription => <article key={prescription.id}>
      <PrescriptionPreview id={prescription.id}/>
      <div>
        <b>Uploaded {new Date(prescription.created_at).toLocaleDateString()}</b>
        <span className={`status ${prescription.status}`}>{prescription.status}</span>
        <p>{prescription.pharmacist_notes || 'Awaiting pharmacist notes.'}</p>
        {prescription.parsed_medicines?.length > 0 && <small>Catalog matches to review: {prescription.parsed_medicines.map(item => item.name).join(', ')}</small>}
      </div>
    </article>)}</div>
  </div>;
}
