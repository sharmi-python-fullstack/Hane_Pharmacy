import { ArrowRight, BadgeCheck, ChevronLeft, ChevronRight, ClipboardPlus, HeartPulse, PackageCheck, Search, ShieldCheck, Sparkles, Truck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';
import ProductCard from '../components/ProductCard';
import HorizontalCarousel from '../components/HorizontalCarousel';
import { copyValue, useSiteCopy } from '../services/siteCopy';

const list = data => data?.results || data || [];

// Real pharmaceutical / wellness stock images for hero banner fallback
const FALLBACK_BANNERS = [
  {
    id: 'fb1',
    title: 'Your health, delivered with care',
    subtitle: 'Prescription medicines, wellness essentials and pharmacist support — all in one trusted pharmacy.',
    cta_label: 'Shop medicines',
    cta_url: '/shop',
    image_url: 'https://images.unsplash.com/photo-1626716493137-b67fe9501e76?auto=format&fit=crop&w=1600&q=85',
    background_color: '#ECFDF5',
  },
  {
    id: 'fb2',
    title: 'Vitamins & Wellness essentials',
    subtitle: 'Explore curated wellness products, vitamins, supplements and everyday care essentials.',
    cta_label: 'Explore wellness',
    cta_url: '/shop?type=wellness',
    image_url: 'https://images.unsplash.com/photo-1517093728277-66b6f944a1c0?auto=format&fit=crop&w=1600&q=85',
    background_color: '#F0FDF4',
  },
  {
    id: 'fb3',
    title: 'Upload your prescription',
    subtitle: 'A licensed pharmacist reviews every Rx order before dispatch. Safe, simple, and secure.',
    cta_label: 'Upload prescription',
    cta_url: '/account?tab=prescriptions',
    image_url: 'https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=1600&q=85',
    background_color: '#EFF6FF',
  },
  {
    id: 'fb4',
    title: 'Fast relief, trusted brands',
    subtitle: 'OTC medicines for pain, fever, allergies and more. No prescription needed.',
    cta_label: 'Shop OTC',
    cta_url: '/shop?type=otc',
    image_url: 'https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?auto=format&fit=crop&w=1600&q=85',
    background_color: '#FFF7ED',
  },
];

export default function Home() {
  const [data, setData] = useState({ banners: [], brands: [], categories: [], products: [], coupons: [], trending: [] });
  const [slide, setSlide] = useState(0);
  const [heroPaused, setHeroPaused] = useState(false);
  const [symptom, setSymptom] = useState('');
  const [email, setEmail] = useState('');
  const [loadIssue, setLoadIssue] = useState(false);
  const [retryCatalog, setRetryCatalog] = useState(0);
  const heroTimerRef = useRef(null);
  const nav = useNavigate();
  const siteCopy = useSiteCopy();
  const c = (path, fallback) => copyValue(siteCopy, path, fallback);

  useEffect(() => {
    const controller = new AbortController();
    const feeds = {
      banners: '/banners/', brands: '/brands/', categories: '/categories/',
      products: '/products/?is_featured=true', coupons: '/coupons/', trending: '/products/?is_trending=true',
    };
    setLoadIssue(false);
    for (const [feed, path] of Object.entries(feeds)) {
      api.get(path, { signal: controller.signal, timeout: 55000 })
        .then(({ data: response }) => { if (!controller.signal.aborted) setData(current => ({ ...current, [feed]: list(response) })); })
        .catch(() => { if (!controller.signal.aborted) setLoadIssue(true); });
    }
    return () => controller.abort();
  }, [retryCatalog]);

  // Auto-advance hero every 6 seconds
  useEffect(() => {
    const banners = data.banners.length ? data.banners : FALLBACK_BANNERS;
    if (banners.length < 2 || heroPaused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined;
    heroTimerRef.current = setInterval(() => setSlide(current => (current + 1) % banners.length), 6000);
    return () => clearInterval(heroTimerRef.current);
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

  const banners = data.banners.length ? data.banners : FALLBACK_BANNERS;
  const banner = banners[slide] || banners[0];
  const quickLinks = [
    [ClipboardPlus, c('home.quick_prescription_title', 'Upload a prescription'), c('home.quick_prescription_body', 'Pharmacist review before dispatch'), '/account?tab=prescriptions'],
    [Truck, c('home.quick_delivery_title', 'Fast, careful delivery'), c('home.quick_delivery_body', 'Track every order live'), '/track-order'],
    [ShieldCheck, c('home.quick_safety_title', 'Medicine safety'), c('home.quick_safety_body', 'Check duplicate active ingredients'), '/cart'],
    [HeartPulse, c('home.quick_help_title', 'Need help?'), c('home.quick_help_body', 'Ask our care assistant'), '/contact'],
  ];

  return <>
    <section
      className="hero-shell"
      onMouseEnter={() => setHeroPaused(true)}
      onMouseLeave={() => setHeroPaused(false)}
      onFocus={() => setHeroPaused(true)}
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setHeroPaused(false); }}
    >
      {banner ? (
        <div className="hero" key={banner.id} style={{ background: banner.background_color }}>
          <div className="hero-copy">
            <span className="eyebrow"><Sparkles size={15}/> {c('home.hero_eyebrow', 'Hane health essentials')}</span>
            <h1>{banner.title}</h1>
            <p>{banner.subtitle}</p>
            <Link className="primary-btn" to={banner.cta_url}>{banner.cta_label}<ArrowRight size={18}/></Link>
          </div>
          {banner.image_url && (
            <img
              src={banner.image_url}
              alt="Hane Pharmacy offer"
              loading="eager"
              onError={e => { e.currentTarget.style.display = 'none'; }}
            />
          )}
          <button className="hero-arrow prev" onClick={() => setSlide((slide - 1 + banners.length) % banners.length)} aria-label="Previous banner"><ChevronLeft/></button>
          <button className="hero-arrow next" onClick={() => setSlide((slide + 1) % banners.length)} aria-label="Next banner"><ChevronRight/></button>
          <div className="dots">{banners.map((_, index) => <button aria-label={`Go to banner ${index + 1}`} onClick={() => setSlide(index)} className={index === slide ? 'active' : ''} key={index}/>)}</div>
        </div>
      ) : (
        <div className="hero loading-hero">
          <div>
            <h1>Care begins with clarity.</h1>
            <p>Shop wellness essentials, upload a prescription, or track an order.</p>
            <Link className="primary-btn" to="/shop">Browse products <ArrowRight size={17}/></Link>
          </div>
        </div>
      )}
      <form className="symptom-search" onSubmit={search}>
        <HeartPulse/>
        <input value={symptom} onChange={event => setSymptom(event.target.value)} placeholder={c('home.symptom_placeholder', 'Search a symptom or product, e.g. mild fever and body ache')}/>
        <button>{c('home.symptom_button', 'Find safe OTC options')} <Search size={17}/></button>
      </form>
    </section>

    {loadIssue && (
      <div className="wrap" role="alert">
        <p>Some store content is unavailable.</p>
        <button className="outline-btn" onClick={() => setRetryCatalog(value => value + 1)}>Reload store content</button>
      </div>
    )}

    <section className="quick-links wrap">
      {quickLinks.map(([Icon, title, description, to]) => (
        <Link to={to} className="quick-card" key={title}>
          <Icon/><span><b>{title}</b><small>{description}</small></span><ArrowRight/>
        </Link>
      ))}
    </section>

    <Section title={c('home.offers_title', "Today\u2019s offers")} action={c('home.offers_action', 'View all offers')} to="/shop?ordering=price">
      <HorizontalCarousel className="offer-carousel" autoAdvance label="offers">
        {data.coupons.map(coupon => (
          <div className="coupon" key={coupon.id}>
            <span>HANE OFFER</span>
            <b>{coupon.code}</b>
            <p>{coupon.description}</p>
            <Link to={`/shop?coupon=${encodeURIComponent(coupon.code)}`}>Shop offer <ArrowRight size={15}/></Link>
          </div>
        ))}
        {!data.coupons.length && (
          <>
            <div className="coupon"><span>HANE OFFER</span><b>CARE10</b><p>10% off your first wellness order over &#8377;599</p><Link to="/shop">Shop now <ArrowRight size={15}/></Link></div>
            <div className="coupon"><span>HANE OFFER</span><b>HANE200</b><p>&#8377;200 off orders above &#8377;1,499</p><Link to="/shop">Shop now <ArrowRight size={15}/></Link></div>
            <div className="coupon"><span>HANE OFFER</span><b>FREE SHIPPING</b><p>Free delivery on all orders over &#8377;499</p><Link to="/shop">Shop now <ArrowRight size={15}/></Link></div>
          </>
        )}
      </HorizontalCarousel>
    </Section>

    <Section title={c('home.categories_title', 'Shop by health category')} action={c('home.categories_action', 'View categories')} to="/categories">
      <div className="category-grid">
        {data.categories.slice(0, 10).map(category => (
          <Link to={`/category/${category.slug}`} className="category-card" key={category.id}>
            {category.image_url
              ? <img src={category.image_url} alt="" loading="lazy" onError={e => { e.currentTarget.style.display = 'none'; }}/>
              : <HeartPulse/>}
            <span>{category.name}</span>
            <ArrowRight size={16}/>
          </Link>
        ))}
      </div>
    </Section>

    <Section title={c('home.featured_title', 'Featured care picks')} action={c('home.featured_action', 'Shop all')} to="/shop">
      <HorizontalCarousel className="product-carousel" autoAdvance label="featured products">
        {data.products.filter(product => product.is_featured).slice(0, 12).map(product => (
          <ProductCard product={product} key={product.id}/>
        ))}
      </HorizontalCarousel>
    </Section>

    <section className="prescription-banner wrap">
      <div>
        <span className="eyebrow">PRESCRIPTION SUPPORT</span>
        <h2>{c('home.prescription_title', 'Upload once. Let a pharmacist review with care.')}</h2>
        <p>{c('home.prescription_body', 'Our AI-assisted scanner can identify catalog matches; a qualified pharmacist still makes the final Rx approval decision.')}</p>
        <Link to="/account?tab=prescriptions" className="primary-btn">
          {c('home.prescription_cta', 'Upload prescription')} <ArrowRight size={18}/>
        </Link>
      </div>
      <div className="rx-art"><ClipboardPlus size={104}/><BadgeCheck size={48}/></div>
    </section>

    <Section title={c('home.brands_title', 'Popular medical brands')} action={c('home.brands_action', 'Browse products')} to="/shop">
      <HorizontalCarousel className="brand-carousel" label="medical brands">
        {data.brands.map(brand => (
          <Link to={`/shop?brand=${brand.slug}`} className="brand-card" key={brand.id}>
            <img
              src={brand.logo_url}
              alt={brand.name}
              loading="lazy"
              onError={e => { e.currentTarget.style.display = 'none'; }}
            />
            <b>{brand.name}</b>
            <small>{brand.offer_text}</small>
          </Link>
        ))}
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
  return (
    <section className="wrap content-section">
      <div className="section-heading">
        <h2>{title}</h2>
        {to && <Link to={to}>{action}<ArrowRight size={17}/></Link>}
      </div>
      {children}
    </section>
  );
}
