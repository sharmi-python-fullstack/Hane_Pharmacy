import { Heart, LogOut, Menu, MessageCircle, Phone, Search, ShoppingBag, Tag, Truck, UserRound, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import api from '../services/api';
import { clearSession, getUser } from '../services/auth';
import { getSavedProducts } from '../services/storeState';
import { copyValue, useSiteCopy } from '../services/siteCopy';
import Chatbot from './Chatbot';
import Logo from './Logo';
import './AnnouncementBar.css';
import './StoreNavigation.css';

export default function Layout({ children }) {
  const [user, setUser] = useState(getUser);
  const [menu, setMenu] = useState(false);
  const [cartCount, setCartCount] = useState(0);
  const [wishlistCount, setWishlistCount] = useState(() => getSavedProducts().length);
  const { pathname, search, hash } = useLocation();
  const catalogQuery = pathname === '/shop' ? new URLSearchParams(search).get('search') || '' : null;
  const [query, setQuery] = useState(catalogQuery ?? '');
  const navigate = useNavigate();
  const siteCopy = useSiteCopy();
  const copy = (key, fallback) => copyValue(siteCopy, key, fallback);
  const navLinks = [
    [copy('navigation.shop', 'Shop'), '/shop'],
    [copy('navigation.categories', 'Categories'), '/categories'],
    [copy('navigation.prescription', 'Upload prescription'), '/account?tab=prescriptions'],
    [copy('navigation.track_order', 'Track order'), '/track-order'],
    [copy('navigation.offers', 'Offers'), '/shop?ordering=price'],
  ];

  // Filter out admin link for non-staff users
  const displayNavLinks = user?.role === 'admin' || user?.role === 'pharmacist' 
    ? navLinks 
    : navLinks;

  useEffect(() => {
    if (catalogQuery !== null) setQuery(catalogQuery);
  }, [catalogQuery]);
  useEffect(() => { setMenu(false); }, [pathname, search, hash]);

  useEffect(() => {
    if (!menu) return undefined;
    const closeOnEscape = event => { if (event.key === 'Escape') setMenu(false); };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [menu]);

  useEffect(() => {
    let controller;
    const refresh = async () => {
      controller?.abort();
      const currentUser = getUser();
      setUser(currentUser);
      if (!currentUser) {
        setCartCount(0);
        return;
      }
      controller = new AbortController();
      const { signal } = controller;
      try {
        const { data } = await api.get('/cart/', { signal });
        if (!signal.aborted) setCartCount((data.cart?.items || []).reduce((sum, item) => sum + item.quantity, 0));
      } catch { /* The active cart or the next auth event can refresh the count. */ }
    };
    const onCartUpdated = event => {
      const delta = Number(event.detail);
      if (Number.isFinite(delta)) setCartCount(count => Math.max(0, count + delta));
    };
    const onWishlistUpdated = () => setWishlistCount(getSavedProducts().length);
    refresh();
    window.addEventListener('hane:auth', refresh);
    window.addEventListener('hane:cart-updated', onCartUpdated);
    window.addEventListener('hane:wishlist-updated', onWishlistUpdated);
    return () => {
      controller?.abort();
      window.removeEventListener('hane:auth', refresh);
      window.removeEventListener('hane:cart-updated', onCartUpdated);
      window.removeEventListener('hane:wishlist-updated', onWishlistUpdated);
    };
  }, []);

  const submitSearch = event => {
    event.preventDefault();
    const term = query.trim();
    setQuery(term);
    const nextSearch = term ? `?${new URLSearchParams({ search: term })}` : '';
    navigate(`/shop${nextSearch}`);
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  };
  const signOut = () => {
    clearSession();
    setMenu(false);
    navigate('/', { replace: true });
  };
  const navLink = ([label, to]) => {
    const [path, queryString] = to.split('?');
    const selected = pathname === path && (queryString
      ? new URLSearchParams(search).toString() === queryString
      : path !== '/shop' || new URLSearchParams(search).toString() !== 'ordering=price');
    return <Link key={to} to={to} aria-current={selected ? 'page' : undefined} className={selected ? 'active' : undefined} onClick={() => setMenu(false)}>{label}</Link>;
  };

  return <>
    <div className="top-strip" role="region" aria-label="Store updates">
      <span className="top-strip-item"><Truck className="top-strip-icon top-strip-delivery-icon" aria-hidden="true"/> {copy('announcement.delivery', 'Free delivery over ₹499')}</span>
      <span className="top-strip-divider" aria-hidden="true">•</span>
      <Link className="top-strip-item top-strip-offer-link" to="/shop?ordering=price"><Tag className="top-strip-icon top-strip-offer-icon" aria-hidden="true"/> {copy('announcement.offers', "Explore today's offers")}</Link>
      <span className="top-strip-divider" aria-hidden="true">•</span>
      <span className="top-strip-item top-strip-note">{copy('announcement.rx', 'Pharmacist-reviewed prescription orders')}</span>
    </div>
    <header className="site-header">
      <div className="header-main storefront-header">
        <button className="mobile-menu" type="button" onClick={() => setMenu(current => !current)} aria-label={menu ? 'Close menu' : 'Open menu'} aria-expanded={menu} aria-controls="store-mobile-menu">
          <Menu aria-hidden="true"/>
        </button>
        <Logo size="large"/>
        <form className="header-search" role="search" aria-label="Store search" onSubmit={submitSearch}>
          <Search size={19} aria-hidden="true"/>
          <input type="search" name="search" value={query} onChange={event => setQuery(event.target.value)} aria-label="Search the store"
            placeholder={copy('search.placeholder', 'Search medicines, wellness & more')}/>
          <button type="submit">{copy('search.button', 'Search')}</button>
        </form>
        <div className="header-actions">
          <Link to="/wishlist" className={`icon-link saved-icon ${wishlistCount ? 'has-saved' : ''}`} aria-label={`Saved products: ${wishlistCount}`}><Heart/><i>{wishlistCount}</i></Link>
          <Link to="/cart" className="icon-link" aria-label={`Shopping cart: ${cartCount} items`}><ShoppingBag/><i>{cartCount}</i></Link>
          {user ? <>
            <Link to="/account" className="login-btn storefront-account" aria-label="My account"><UserRound aria-hidden="true"/><span>{user.first_name || 'Account'}</span></Link>
            <button className="storefront-sign-out sign-out-prominent" type="button" onClick={signOut}><LogOut size={18} aria-hidden="true"/> Sign out</button>
          </> : <Link className="login-btn" to="/auth"><UserRound aria-hidden="true"/> Login</Link>}
        </div>
      </div>
      <nav className="desktop-nav" aria-label="Shop navigation">
        {navLinks.map(navLink)}
        {(user?.role === 'admin' || user?.role === 'pharmacist' || user?.is_superuser) &&
          <Link to="/admin" className={pathname === '/admin' ? 'active' : undefined}>Admin panel</Link>}
      </nav>
    </header>
    {menu && <aside className="mobile-drawer" id="store-mobile-menu">
      <button type="button" onClick={() => setMenu(false)} aria-label="Close navigation"><X aria-hidden="true"/></button>
      <Logo/>
      <nav aria-label="Mobile shop navigation">
        {navLinks.map(navLink)}
        {['Saved products', 'About Hane', 'Contact'].map((label, index) => navLink([label, ['/wishlist', '/about', '/contact'][index]]))}
        {(user?.role === 'admin' || user?.role === 'pharmacist') && navLink(['Admin panel', '/admin'])}
      </nav>
      {user && <button className="sign-out-mobile" type="button" onClick={signOut}><LogOut size={18}/> Sign out</button>}
    </aside>}
    <main>{children}</main>
    <Footer siteCopy={siteCopy}/>
    <Chatbot user={user}/>
    <a
      href="https://wa.me/919999999999?text=Hi%20Hane%20Pharmacy%2C%20I%20need%20help!"
      className="whatsapp-fab"
      target="_blank"
      rel="noreferrer"
      aria-label="Chat on WhatsApp"
      title="Chat on WhatsApp"
    >
      <svg viewBox="0 0 24 24" fill="currentColor" width="28" height="28"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/></svg>
    </a>
  </>;
}

function Footer({siteCopy}){const [cms,setCms]=useState();useEffect(()=>{api.get('/content/footer/').then(r=>setCms(r.data)).catch(()=>{})},[]);const c=(path,fallback)=>copyValue(siteCopy,path,fallback);const defaults=[{title:'Hane Pharmacy',links:[['About us','/about'],['FAQs','/about#faqs'],['Contact us','/contact'],['My account','/account']]},{title:'Shop',links:[['All products','/shop'],['Categories','/categories'],['Offers & coupons','/shop?ordering=price'],['Track order','/track-order']]},{title:'Care services',links:[['Upload prescription','/account?tab=prescriptions'],['Medicine safety','/cart'],['Refill reminders','/account'],['Chat with us','/contact']]},{title:'Policies',links:[['Privacy policy','/privacy-policy'],['Terms & conditions','/terms'],['Returns & cancellations','/terms#returns'],['Delivery information','/terms#delivery']]}];const columns=cms?.data?.columns||defaults;const social=cms?.data?.social||{facebook:'https://facebook.com',instagram:'https://instagram.com',linkedin:'https://linkedin.com',youtube:'https://youtube.com'};return <footer className="footer"><div className="footer-grid"><div><Logo/><p>{cms?.body||'Trusted medicines and everyday wellness, delivered with care.'}</p><div className="socials"><a href={social.facebook} target="_blank" rel="noreferrer" aria-label="Facebook">f</a><a href={social.instagram} target="_blank" rel="noreferrer" aria-label="Instagram">◎</a><a href={social.linkedin} target="_blank" rel="noreferrer" aria-label="LinkedIn">in</a><a href={social.youtube} target="_blank" rel="noreferrer" aria-label="YouTube">▶</a></div></div>{columns.map(column=><FooterCol key={column.title} title={column.title} links={column.links}/>)}</div><div className="footer-bottom"><span>{c('footer.copyright',`© ${new Date().getFullYear()} Hane Pharmacy. All rights reserved.`)}</span><span>{c('footer.payment_note','Secure payments via Razorpay')}</span></div></footer>}
function FooterCol({title,links}){return <div><h3>{title}</h3>{links.map(([label,to])=>/^(https?:\/\/|mailto:|tel:)/i.test(to)?<a key={label} href={to} target={/^https?:\/\//i.test(to)?'_blank':undefined} rel={/^https?:\/\//i.test(to)?'noreferrer':undefined}>{label}</a>:to.startsWith('/')?<Link key={label} to={to}>{label}</Link>:<span key={label}>{label}</span>)}</div>}
