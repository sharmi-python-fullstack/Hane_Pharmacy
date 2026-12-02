import { Bot, Send, X } from 'lucide-react';
import { useState } from 'react';
import api from '../services/api';

export default function Chatbot() {
  const [open, setOpen] = useState(false), [message, setMessage] = useState(''), [messages, setMessages] = useState([{from:'bot', text:'Hi! I can help with orders, prescriptions, FAQ, and finding OTC products.'}]);
  const send = async (e) => { e.preventDefault(); if (!message.trim()) return; const question = message.trim(); setMessages(m => [...m, {from:'user', text:question}]); setMessage(''); try { const {data} = await api.post('/chatbot/', {message: question}); setMessages(m => [...m, {from:'bot', text:data.answer}]); } catch { setMessages(m => [...m, {from:'bot', text:'I’m having trouble connecting right now. Please use Contact Us for help.'}]); } };
  return <div className="chatbot">{open && <section className="chat-panel"><header><span><Bot size={18}/> Hane Care assistant</span><button onClick={() => setOpen(false)} aria-label="Close chat"><X/></button></header><div className="chat-messages">{messages.map((m,i) => <p key={i} className={m.from}>{m.text}</p>)}</div><form onSubmit={send}><input aria-label="Chat message" value={message} onChange={e=>setMessage(e.target.value)} placeholder="Ask about your order…"/><button aria-label="Send"><Send size={17}/></button></form><small>General information only — not medical advice.</small></section>}<button className="chat-fab" onClick={() => setOpen(!open)} aria-label="Open Hane care assistant"><Bot/></button></div>;
}
