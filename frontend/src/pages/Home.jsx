import { ArrowRight, BadgeCheck, ChevronLeft, ChevronRight, ClipboardPlus, HeartPulse, PackageCheck, Search, ShieldCheck, Sparkles, Truck } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';
import ProductCard from '../components/ProductCard';
import HorizontalCarousel from '../components/HorizontalCarousel';
import { copyValue, useSiteCopy } from '../services/siteCopy';

const list = data => data?.results || data || [];

export default function Home() {
  const [data, setData] = useState({ banners: [], brands: [], categories: [], products: [], coupons: [] });
  const [slide, setSlide] = useState(0);
  const [heroPaused, setHeroPaused] = useState(false);
  const [symptom, setSymptom] = useState('');
  const [email, setEmail] = useState('');
  const nav = useNavigate();
  const siteCopy = useSiteCopy();
  const c = (path, fallback) => copyValue(siteCopy, path, fallback);

  useEffect(() => {
    Promise.all([
      api.get('/banners/'),
      api.get('/brands/'),
      api.get('/categories/'),
      api.get('/products/?is_featured=true'),
      api.get('/coupons/'),
      api.get('/products/?is_trending=true'),
    ]).then(([banners, brands, categories, products, coupons, trending]) => {
      setData({
        banners: list(banners.data),
        brands: list(brands.data),
        categories: list(categories.data),
        products: list(products.data),
        trending: list(trending.data),
        coupons: list(coupons.data),
      });
    }).catch(() => toast.error('Could not load the pharmacy catalog. Start the backend and seed it first.'));
  }, []);

  useEffect(() => {
    if (data.banners.length < 2 || heroPaused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined;
    const timer = setInterval(() => setSlide(current => (current + 1) % data.banners.length), 6000);
    return () => clearInterval(timer);
  }, [data.banners.length, heroPaused]);

  const search = event => {
    event.preventDefault();
    if (symptom.trim()) nav(`/shop?search=${encodeURIComponent(symptom)}`);
  };

  const subscribe = async event => {
    event.preventDefault();
    try {
      const response = await api.post('/newsletter/subscribe/', { email });
      toast.success(response.data.detail);
      setEmail('');
    } catch (error) {
      toast.error(endpointError(error));
    }
  };

  const banner = data.banners[slide];
  const quickLinks = [
    [ClipboardPlus, c('home.quick_prescription_title', 'Upload a prescription'), c('home.quick_prescription_body', 'Pharmacist review before dispatch'), '/account?tab=prescriptions'],
    [Truck, c('home.quick_delivery_title', 'Fast, careful delivery'), c('home.quick_delivery_body', 'Track every order live'), '/track-order'],
    [ShieldCheck, c('home.quick_safety_title', 'Medicine safety'), c('home.quick_safety_body', 'Check duplicate active ingredients'), '/cart'],
    [HeartPulse, c('home.quick_help_title', 'Need help?'), c('home.quick_help_body', 'Ask our care assistant'), '/contact'],
  ];

  return <>
    <section className="hero-shell" onMouseEnter={() => setHeroPaused(true)} onMouseLeave={() => setHeroPaused(false)} onFocus={() => setHeroPaused(true)} onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setHeroPaused(false); }}>
      {banner ? (
        <div className="hero" key={banner.id} style={{ background: banner.background_color }}>
          <div className="hero-copy">
            <span className="eyebrow"><Sparkles size={15}/> {c('home.hero_eyebrow', 'Hane health essentials')}</span>
            <h1>{banner.title}</h1>
            <p>{banner.subtitle}</p>
            <Link className="primary-btn" to={banner.cta_url}>{banner.cta_label}<ArrowRight size={18}/></Link>
          </div>
          {banner.image_url && <img src={banner.image_url} alt="Hane Pharmacy offer"/>}
          <button className="hero-arrow prev" onClick={() => setSlide((slide - 1 + data.banners.length) % data.banners.length)} aria-label="Previous banner"><ChevronLeft/></button>
          <button className="hero-arrow next" onClick={() => setSlide((slide + 1) % data.banners.length)} aria-label="Next banner"><ChevronRight/></button>
          <div className="dots">{data.banners.map((_, index) => <button aria-label={`Go to banner ${index + 1}`} onClick={() => setSlide(index)} className={index === slide ? 'active' : ''} key={index}/>)}</div>
        </div>
      ) : (
        <div className="hero loading-hero">
          <div><h1>Care begins with clarity.</h1><p>Loading your Hane Pharmacy storefront…</p></div>
        </div>
      )}
      <form className="symptom-search" onSubmit={search}>
        <HeartPulse/>
        <input value={symptom} onChange={event => setSymptom(event.target.value)} placeholder={c('home.symptom_placeholder', 'Search a symptom or product, e.g. mild fever and body ache')}/>
        <button>{c('home.symptom_button', 'Find safe OTC options')} <Search size={17}/></button>
      </form>
    </section>

    <section className="quick-links wrap">
      {quickLinks.map(([Icon, title, description, to]) => <Link to={to} className="quick-card" key={title}>
        <Icon/><span><b>{title}</b><small>{description}</small></span><ArrowRight/>
      </Link>)}
    </section>

    <Section title={c('home.offers_title', 'Today’s offers')} action={c('home.offers_action', 'View all offers')} to="/shop?ordering=price">
      <HorizontalCarousel className="offer-carousel" autoAdvance label="offers">
        {data.coupons.map(coupon => <div className="coupon" key={coupon.id}>
          <span>HANE OFFER</span><b>{coupon.code}</b><p>{coupon.description}</p>
          <Link to={`/shop?coupon=${encodeURIComponent(coupon.code)}`}>Shop offer <ArrowRight size={15}/></Link>
        </div>)}
        {!data.coupons.length && <div className="coupon"><b>Fresh offers loading</b><p>Seed the catalog to add admin-managed coupons.</p></div>}
      </HorizontalCarousel>
    </Section>

    <Section title={c('home.categories_title', 'Shop by health category')} action={c('home.categories_action', 'View categories')} to="/categories">
      <div className="category-grid">{data.categories.slice(0, 10).map(category => <Link to={`/category/${category.slug}`} className="category-card" key={category.id}>
        {category.image_url ? <img src={category.image_url} alt=""/> : <HeartPulse/>}<span>{category.name}</span><ArrowRight size={16}/>
      </Link>)}</div>
    </Section>

    <Section title={c('home.featured_title', 'Featured care picks')} action={c('home.featured_action', 'Shop all')} to="/shop">
      <HorizontalCarousel className="product-carousel" autoAdvance label="featured products">
        {data.products.filter(product => product.is_featured).slice(0, 12).map(product => <ProductCard product={product} key={product.id}/>)}
      </HorizontalCarousel>
    </Section>

    <section className="prescription-banner wrap">
      <div>
        <span className="eyebrow">PRESCRIPTION SUPPORT</span>
        <h2>{c('home.prescription_title', 'Upload once. Let a pharmacist review with care.')}</h2>
        <p>{c('home.prescription_body', 'Our AI-assisted scanner can identify catalog matches; a qualified pharmacist still makes the final Rx approval decision.')}</p>
        <Link to="/account?tab=prescriptions" className="primary-btn">{c('home.prescription_cta', 'Upload prescription')} <ArrowRight size={18}/></Link>
      </div>
      <div className="rx-art"><ClipboardPlus size={104}/><BadgeCheck size={48}/></div>
    </section>

    <Section title={c('home.brands_title', 'Popular medical brands')} action={c('home.brands_action', 'Browse products')} to="/shop">
      <HorizontalCarousel className="brand-carousel" label="medical brands">
        {data.brands.map(brand => <Link to={`/shop?brand=${brand.slug}`} className="brand-card" key={brand.id}>
          <img src={brand.logo_url} alt={brand.name}/><b>{brand.name}</b><small>{brand.offer_text}</small>
        </Link>)}
      </HorizontalCarousel>
    </Section>

    <Section title={c('home.trending_title', 'Trending now')} action={c('home.trending_action', 'See all')} to="/shop">
      <HorizontalCarousel className="product-carousel" label="trending products">
        {data.trending?.map(product => <ProductCard product={product} key={product.id}/>)}
      </HorizontalCarousel>
    </Section>

    <section className="trust-strip">
      <div><Truck/><span><b>{c('home.trust_delivery_title', 'Delivery you can follow')}</b><small>{c('home.trust_delivery_body', 'Live tracking and status emails')}</small></span></div>
      <div><ShieldCheck/><span><b>{c('home.trust_rx_title', 'Pharmacist-aware care')}</b><small>{c('home.trust_rx_body', 'Rx review before dispatch')}</small></span></div>
      <div><PackageCheck/><span><b>{c('home.trust_products_title', 'Authentic products')}</b><small>{c('home.trust_products_body', 'Trusted brand catalog')}</small></span></div>
    </section>

    <section className="newsletter wrap">
      <div>
        <span className="eyebrow">{c('newsletter.eyebrow', 'WELLNESS NOTES')}</span>
        <h2>{c('newsletter.title', 'Simple health updates, useful offers.')}</h2>
        <p>{c('newsletter.body', 'Subscribe for Hane Pharmacy news. One-click unsubscribe is included in every email.')}</p>
      </div>
      <form onSubmit={subscribe}>
        <input type="email" required value={email} onChange={event => setEmail(event.target.value)} placeholder={c('newsletter.placeholder', 'you@example.com')}/>
        <button className="primary-btn">{c('newsletter.button', 'Subscribe')} <ArrowRight size={17}/></button>
      </form>
    </section>
  </>;
}

export function Section({ title, action, to, children }) {
  return <section className="wrap content-section"><div className="section-heading"><h2>{title}</h2>{to && <Link to={to}>{action}<ArrowRight size={17}/></Link>}</div>{children}</section>;
}
