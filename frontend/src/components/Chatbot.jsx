import { Bot, ChevronLeft, ChevronRight, MessageCircle, Minus, Plus, Search, Send, ShoppingBag, Trash2, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useLocation } from 'react-router-dom';
import api, { endpointError } from '../services/api';
import { getUser } from '../services/auth';
import { notifyCartCountChange } from '../services/storeState';
import { imageFor } from './ProductCard';
import './Chatbot.css';

const initialMessages = [{ from: 'bot', text: 'Hi! Ask about store policies, delivery, or your prescription. Use Products or Cart to shop right here.' }];
const topics = [
  ['Track an order', 'How do I track my order?'],
  ['Prescription help', 'How do I upload a prescription?'],
  ['Payment options', 'What payment options are available?'],
  ['Returns', 'How do returns work?'],
];
const money = value => `₹${Number(value).toFixed(2)}`;

let contactRequest;
let contactExpiresAt = 0;

function getContactDetails() {
  if (Date.now() >= contactExpiresAt) {
    contactExpiresAt = Date.now() + 60_000;
    contactRequest = api.get('/content/contact-details/', { timeout: 55_000 }).then(({ data }) => data?.data)
      .catch(() => {
        contactExpiresAt = 0;
        return null;
      });
  }
  return contactRequest;
}

function whatsappLink(raw) {
  const value = String(raw || '').trim();
  const linkPhone = value.match(/^https:\/\/wa\.me\/([1-9]\d{7,14})(?:\?.*)?$/i)?.[1];
  const phone = linkPhone || value.replace(/[\s()+.-]/g, '');
  if (!/^[1-9]\d{7,14}$/.test(phone)) return '';
  return `https://wa.me/${phone}?text=${encodeURIComponent('Hi Hane Pharmacy, I would like help with my order.')}`;
}

function helpfulLink(question) {
  if (/return|refund|cancel/i.test(question)) return ['/terms#returns', 'Read returns and cancellation information'];
  if (/prescription|\brx\b/i.test(question)) return ['/account?tab=prescriptions', 'Manage prescriptions'];
  if (/track|order status|delivery|shipping/i.test(question)) return ['/track-order', 'Open order tracking'];
  if (/contact|support|hours|address/i.test(question)) return ['/contact', 'Open Contact Us'];
  return null;
}

export default function Chatbot() {
  const { pathname, search } = useLocation();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState('chat');
  const [user, setUser] = useState(getUser);
  const [whatsapp, setWhatsapp] = useState('');
  const [messages, setMessages] = useState(initialMessages);
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [productQuery, setProductQuery] = useState('');
  const [productSearch, setProductSearch] = useState({ term: '', page: 1 });
  const [products, setProducts] = useState(null);
  const [productError, setProductError] = useState('');
  const [cart, setCart] = useState(null);
  const [cartError, setCartError] = useState('');
  const [cartVersion, setCartVersion] = useState(0);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const toggle = useRef(null);
  const panelHeading = useRef(null);
  const history = useRef(null);
  const session = useRef(0);

  useEffect(() => {
    let active = true;
    getContactDetails().then(contact => {
      if (active) setWhatsapp(whatsappLink(contact?.whatsapp));
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    const syncAccount = () => {
      const currentUser = getUser();
      session.current += 1;
      setUser(currentUser);
      setCart(null);
      setNotice(null);
      setMessages(initialMessages);
      setSending(false);
      setBusy(false);
    };
    const syncCart = () => setCartVersion(version => version + 1);
    window.addEventListener('hane:auth', syncAccount);
    window.addEventListener('hane:cart-updated', syncCart);
    return () => {
      window.removeEventListener('hane:auth', syncAccount);
      window.removeEventListener('hane:cart-updated', syncCart);
    };
  }, []);

  useEffect(() => {
    if (open) panelHeading.current?.focus();
  }, [open]);

  useEffect(() => {
    if (open && mode === 'chat' && history.current) history.current.scrollTop = history.current.scrollHeight;
  }, [open, mode, messages, sending]);

  useEffect(() => {
    if (!open || mode !== 'products') return undefined;
    const controller = new AbortController();
    setProducts(null);
    setProductError('');
    api.get('/products/', {
      params: { search: productSearch.term, page: productSearch.page, ordering: 'name' },
      signal: controller.signal,
      timeout: 55_000,
    }).then(({ data }) => {
      if (!controller.signal.aborted) setProducts(Array.isArray(data) ? { results: data } : data);
    }).catch(error => {
      if (!controller.signal.aborted) setProductError(endpointError(error));
    });
    return () => controller.abort();
  }, [open, mode, productSearch]);

  useEffect(() => {
    if (!open || mode !== 'cart' || !user) return undefined;
    const controller = new AbortController();
    setCartError('');
    api.get('/cart/', { signal: controller.signal, timeout: 55_000 }).then(({ data }) => {
      if (!controller.signal.aborted) setCart(data.cart);
    }).catch(error => {
      if (!controller.signal.aborted) setCartError(endpointError(error));
    });
    return () => controller.abort();
  }, [open, mode, user, cartVersion]);

  function close() {
    setOpen(false);
    toggle.current?.focus();
  }

  function showMode(view) {
    setNotice(null);
    setMode(view);
  }

  function showProducts(term) {
    if (term !== undefined) {
      setProductQuery(term);
      setProductSearch({ term, page: 1 });
    }
    showMode('products');
  }

  async function send(question) {
    const text = question.trim();
    if (!text || sending) return;
    setMessage('');
    const find = text.match(/^(?:find|search for|show me|browse)\s+(.+?)[.!?]*$/i);
    const add = text.match(/^add\s+(.+?)(?:\s+to (?:my |the )?cart)?[.!?]*$/i);
    if (find || add) {
      showProducts((find?.[1] || add[1]).trim());
      return;
    }
    if (/^(?:show (?:me )?)?(?:my |the )?cart[.!?]*$/i.test(text) || /^remove\b.*\bcart\b/i.test(text)) {
      showMode('cart');
      return;
    }

    setMessages(current => [...current, { from: 'user', text }]);
    const activeSession = session.current;
    setSending(true);
    try {
      const { data } = await api.post('/chatbot/', { message: text }, { timeout: 30_000 });
      if (activeSession === session.current) {
        setMessages(current => [...current, { from: 'bot', text: data.answer, link: helpfulLink(text) }]);
      }
    } catch {
      if (activeSession === session.current) {
        setMessages(current => [...current, {
          from: 'bot', text: 'I couldn’t connect right now. You can retry here or contact the store.',
          link: ['/contact', 'Open Contact Us'],
        }]);
      }
    } finally {
      if (activeSession === session.current) setSending(false);
    }
  }

  async function updateCart(action, item, quantity = 1) {
    if (!user || busy) return;
    const activeSession = session.current;
    setBusy(true);
    setNotice(null);
    try {
      if (action === 'add') {
        const { data } = await api.post('/cart/', { product_id: item.id, quantity: 1 }, { timeout: 30_000 });
        if (activeSession !== session.current) return;
        setCart(data);
        notifyCartCountChange(1);
        setNotice({ text: `${item.name} added.`, showCart: true });
      } else if (action === 'remove') {
        await api.delete(`/cart/items/${item.id}/`, { timeout: 30_000 });
        if (activeSession !== session.current) return;
        setCart(current => current && { ...current, items: current.items.filter(row => row.id !== item.id) });
        notifyCartCountChange(-item.quantity);
        setNotice({ text: `${item.product.name} removed.` });
      } else {
        const { data } = await api.patch(`/cart/items/${item.id}/`, { quantity }, { timeout: 30_000 });
        if (activeSession !== session.current) return;
        setCart(current => current && { ...current, items: current.items.map(row => row.id === item.id ? data : row) });
        notifyCartCountChange(quantity - item.quantity);
      }
    } catch (error) {
      if (activeSession === session.current) setNotice({ text: endpointError(error), error: true });
    } finally {
      if (activeSession === session.current) setBusy(false);
    }
  }

  const signIn = <Link className="hane-chat-link" to="/auth" state={{ from: pathname + search }}>Sign in to use your cart</Link>;
  const total = cart?.items.reduce((sum, item) => sum + Number(item.product.price) * item.quantity, 0) || 0;

  return createPortal(<div className="hane-support">
    {open && <section className="hane-support-panel" id="hane-support-panel" aria-labelledby="hane-support-title" onKeyDown={event => { if (event.key === 'Escape') close(); }}>
      <header className="hane-support-header">
        <div><Bot size={24} aria-hidden="true"/><h2 id="hane-support-title" ref={panelHeading} tabIndex={-1}>Hane Care</h2></div>
        <button type="button" className="hane-chat-icon" onClick={close} aria-label="Close support"><X size={22}/></button>
      </header>

      <nav className="hane-chat-modes" aria-label="Hane Care options">
        <button type="button" aria-pressed={mode === 'chat'} onClick={() => showMode('chat')}><MessageCircle size={17}/> Chat</button>
        <button type="button" aria-pressed={mode === 'products'} onClick={() => showProducts()}><Search size={17}/> Products</button>
        <button type="button" aria-pressed={mode === 'cart'} onClick={() => showMode('cart')}><ShoppingBag size={17}/> Cart</button>
      </nav>

      {mode === 'chat' && <>
        <div className="hane-chat-body" tabIndex={0} aria-label="Chat history" role="log" ref={history}>
          {messages.map((entry, index) => <div key={index} className={`hane-chat-message ${entry.from}`}>
            <p>{entry.text}</p>
            {entry.link && <Link className="hane-chat-link" to={entry.link[0]}>{entry.link[1]}</Link>}
          </div>)}
          {sending && <p className="hane-chat-status" role="status">Finding an answer…</p>}
        </div>
        <div className="hane-chat-topics" aria-label="Suggested questions">
          {topics.map(([label, question]) => <button key={label} type="button" disabled={sending} onClick={() => send(question)}>{label}</button>)}
        </div>
        <form className="hane-chat-form" onSubmit={event => { event.preventDefault(); send(message); }}>
          <input aria-label="Chat message" value={message} maxLength={500} onChange={event => setMessage(event.target.value)} placeholder="Ask about the store…"/>
          <button type="submit" disabled={sending || !message.trim()} aria-label="Send message"><Send size={19}/></button>
        </form>
        <small className="hane-chat-disclaimer">Store help and general information only. Please leave medical details out of the chat.</small>
      </>}

      {mode === 'products' && <>
        <form className="hane-chat-form hane-chat-search" onSubmit={event => {
          event.preventDefault();
          setProductSearch({ term: productQuery.trim(), page: 1 });
        }}>
          <input type="search" aria-label="Search products in chat" value={productQuery} maxLength={150} onChange={event => setProductQuery(event.target.value)} placeholder="Product, brand or category"/>
          <button type="submit" aria-label="Search products"><Search size={19}/></button>
        </form>
        <div className="hane-chat-body hane-chat-catalog">
          {!user && <p>{signIn}.</p>}
          {productError && <p role="alert">{productError} <button className="hane-chat-link" type="button" onClick={() => setProductSearch(current => ({ ...current }))}>Retry search</button></p>}
          {!products && !productError && <p role="status">Finding products…</p>}
          {products?.results.length === 0 && <p>No products found. Try a different search.</p>}
          {products?.results.map(product => {
            const available = product.stock_quantity > 0 && !product.is_demo;
            return <article key={product.id} className="hane-chat-item">
              <img src={imageFor(product)} alt="" loading="lazy"/>
              <div><Link to={`/product/${product.slug}`} className="hane-chat-link">{product.name}</Link><span>{money(product.price)}</span></div>
              {available && user
                ? <button type="button" className="hane-chat-control" disabled={busy} onClick={() => updateCart('add', product)} aria-label={`Add ${product.name} to cart`}><Plus size={16}/> Add</button>
                : !available && <small className="hane-chat-unavailable">Unavailable</small>}
            </article>;
          })}
          {(products?.previous || products?.next) && <div className="hane-chat-pagination">
            <button type="button" className="hane-chat-icon" aria-label="Previous products" disabled={!products.previous} onClick={() => setProductSearch(current => ({ ...current, page: current.page - 1 }))}><ChevronLeft size={19}/></button>
            <span>Page {productSearch.page}</span>
            <button type="button" className="hane-chat-icon" aria-label="Next products" disabled={!products.next} onClick={() => setProductSearch(current => ({ ...current, page: current.page + 1 }))}><ChevronRight size={19}/></button>
          </div>}
        </div>
      </>}

      {mode === 'cart' && <>
        <div className="hane-chat-body hane-chat-catalog">
          {!user && <p>{signIn}.</p>}
          {user && cartError && <p role="alert">{cartError} <button className="hane-chat-link" type="button" onClick={() => setCartVersion(version => version + 1)}>Retry cart</button></p>}
          {user && !cart && !cartError && <p role="status">Loading your cart…</p>}
          {user && cart?.items.length === 0 && <p>Your cart is empty. <button type="button" className="hane-chat-link" onClick={() => showProducts()}>Browse products</button></p>}
          {user && cart?.items.map(item => <article key={item.id} className="hane-chat-item hane-chat-cart-item">
            <img src={imageFor(item.product)} alt="" loading="lazy"/>
            <div><b>{item.product.name}</b><span>{money(Number(item.product.price) * item.quantity)}</span></div>
            <div className="hane-chat-quantity">
              <button type="button" className="hane-chat-icon" aria-label={`Decrease quantity of ${item.product.name}`} disabled={busy || item.quantity < 2} onClick={() => updateCart('quantity', item, item.quantity - 1)}><Minus size={17}/></button>
              <span aria-label={`Quantity ${item.quantity}`}>{item.quantity}</span>
              <button type="button" className="hane-chat-icon" aria-label={`Increase quantity of ${item.product.name}`} disabled={busy || item.quantity >= item.product.stock_quantity} onClick={() => updateCart('quantity', item, item.quantity + 1)}><Plus size={17}/></button>
              <button type="button" className="hane-chat-icon" aria-label={`Remove ${item.product.name} from cart`} disabled={busy} onClick={() => updateCart('remove', item)}><Trash2 size={17}/></button>
            </div>
          </article>)}
        </div>
        {user && cart?.items.length > 0 && <div className="hane-chat-total">
          <b>Subtotal {money(total)}</b>
          <Link className="hane-chat-control" to="/checkout">Checkout</Link>
        </div>}
      </>}

      {notice && <div className="hane-chat-notice" role={notice.error ? 'alert' : 'status'}>
        {notice.text}
        {notice.showCart && <button className="hane-chat-link" type="button" onClick={() => showMode('cart')}>View cart</button>}
      </div>}
    </section>}

    <div className="hane-support-launchers">
      {whatsapp
        ? <a className="hane-support-launcher whatsapp" href={whatsapp} target="_blank" rel="noopener noreferrer" aria-label="Chat with Hane Pharmacy on WhatsApp" title="WhatsApp"><MessageCircle size={24}/><span>WhatsApp</span></a>
        : <Link className="hane-support-launcher whatsapp" to="/contact" aria-label="Contact the store" title="WhatsApp contact has not been configured"><MessageCircle size={24}/><span>Contact</span></Link>}
      <button type="button" className="hane-support-launcher chat" ref={toggle} aria-expanded={open} aria-controls={open ? 'hane-support-panel' : undefined} onClick={() => open ? close() : setOpen(true)}>
        {open ? <X size={25}/> : <Bot size={25}/>}<span>{open ? 'Close chat' : 'Ask Hane'}</span>
      </button>
    </div>
  </div>, document.body);
}
