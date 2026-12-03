import { ChevronDown, Mail, MapPin, Phone, Send } from 'lucide-react';
import {useEffect,useState} from 'react';import toast from 'react-hot-toast';import api,{endpointError} from '../services/api';
import { copyValue, useSiteCopy } from '../services/siteCopy';
import PageState from '../components/PageState';
import usePageData from '../services/usePageData';
export function About(){const{data,error,retry}=usePageData('/content/about-us/');if(!data)return <PageState title={error?'About page unavailable':'Loading About Hane Pharmacy'} error={error} retry={retry}/>;return <div className="wrap page cms-page"><span className="eyebrow">ABOUT HANE PHARMACY</span><h1>{data.title}</h1><p className="lead">{data.body}</p><div className="about-cards"><article><h2>Our mission</h2><p>{data.data?.mission}</p></article><article><h2>Pharmacy information</h2><p>{data.data?.license_note}</p></article></div><section id="faqs"><h2>Frequently asked questions</h2>{(data.data?.faqs||[]).map((f,i)=><details key={i}><summary>{f.q}<ChevronDown/></summary><p>{f.a}</p></details>)}</section></div>}
export function Legal({ contentKey }) {
  const [data, setData] = useState();
  const [error, setError] = useState('');
  const siteCopy = useSiteCopy();
  useEffect(() => {
    const controller = new AbortController();
    api.get(`/content/${contentKey}/`, { signal: controller.signal })
      .then(response => setData(response.data))
      .catch(() => { if (!controller.signal.aborted) setError('This policy is currently unavailable.'); });
    return () => controller.abort();
  }, [contentKey]);
  if (error) return <div className="wrap page"><h1>Policy unavailable</h1><p>{error}</p></div>;
  if (!data) return <Loading/>;
  const sections = data.data?.sections;
  return <div className="wrap page legal">
    <span className="eyebrow">{copyValue(siteCopy, 'legal.eyebrow', 'HANE PHARMACY')}</span>
    <h1>{data.title}</h1>
    <p>{data.body}</p>
    {contentKey === 'terms' && ['returns', 'delivery'].map(section => (
      <section key={section} id={section}>
        <h2>{sections?.[section]?.title || (section === 'returns' ? 'Returns & cancellations' : 'Delivery information')}</h2>
        <p>{sections?.[section]?.body || (section === 'returns' ? 'Contact the store team for help with a specific order.' : 'Check the order tracking page for your delivery status.')}</p>
      </section>
    ))}
  </div>;
}
export function Contact(){const{data:content,error,retry}=usePageData('/content/contact-details/');const[form,setForm]=useState({name:'',email:'',phone:'',subject:'',message:''});const send=async e=>{e.preventDefault();try{await api.post('/contact/',form);toast.success('Your message was sent. Our care team will reply soon.');setForm({name:'',email:'',phone:'',subject:'',message:''})}catch(err){toast.error(endpointError(err))}};return <div className="wrap page contact-page"><div><span className="eyebrow">WE’RE HERE TO HELP</span><h1>{content?.title||'Contact Hane Pharmacy'}</h1><p>{content?.body}</p>{error&&<div role="alert"><p>Contact details are unavailable.</p><button className="outline-btn" onClick={retry}>Retry details</button></div>}<div className="contact-details"><p><Phone/> {content?.data?.phone||(error?'Unavailable':'Loading…')}</p><p><Mail/> {content?.data?.email||(error?'Unavailable':'Loading…')}</p><p><MapPin/> {content?.data?.address||(error?'Unavailable':'Loading…')}</p></div></div><form className="contact-form" onSubmit={send}><h2>Send an inquiry</h2>{[['name','Your name'],['email','Email address'],['phone','Phone (optional)'],['subject','Subject']].map(([key,label])=><input key={key} required={key!=='phone'} type={key==='email'?'email':'text'} placeholder={label} value={form[key]} onChange={e=>setForm({...form,[key]:e.target.value})}/>)}<textarea required placeholder="How can we help?" value={form.message} onChange={e=>setForm({...form,message:e.target.value})}/><button className="primary-btn">Send message <Send/></button></form></div>}
export function Loading(){return <div className="wrap page"><div className="loading-product"/></div>}
