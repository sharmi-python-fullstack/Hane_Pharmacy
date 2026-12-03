import { Filter, Search, SlidersHorizontal, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useSearchParams } from 'react-router-dom';
import api, { getAll } from '../services/api';
import ProductCard from '../components/ProductCard';
import { copyValue, useSiteCopy } from '../services/siteCopy';

let facetRequest;
let facetExpiresAt = 0;

function loadFacets() {
  if (!facetRequest || Date.now() >= facetExpiresAt) {
    facetExpiresAt = Date.now() + 60000;
    facetRequest = Promise.all([getAll('/categories/'), getAll('/brands/')]).catch(error => {
      facetRequest = undefined;
      throw error;
    });
  }
  return facetRequest;
}

export default function Shop() {
  const [params, setParams] = useSearchParams();
  const [products, setProducts] = useState([]), [categories, setCategories] = useState([]), [brands, setBrands] = useState([]);
  const [loading, setLoading] = useState(true), [error, setError] = useState(''), [filtersOpen, setFiltersOpen] = useState(false), [meta, setMeta] = useState({});
  const search = params.get('search') || '', page = Math.max(1, Number(params.get('page')) || 1);
  const queryString = params.toString();
  const coupon = params.get('coupon') || '';
  const [searchInput, setSearchInput] = useState(search);
  const [retry, setRetry] = useState(0);
  const siteCopy = useSiteCopy();
  const c = (path, fallback) => copyValue(siteCopy, path, fallback);
  useEffect(() => {
    let active = true;
    loadFacets().then(([categoryOptions, brandOptions]) => {
      if (!active) return;
      setCategories(categoryOptions);
      setBrands(brandOptions);
    }).catch(() => {});
    return () => { active = false; };
  }, []);
  useEffect(() => setSearchInput(search), [search]);
  useEffect(() => { if (coupon) window.sessionStorage.setItem('hane:checkout-coupon', coupon.toUpperCase()); }, [coupon]);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setLoading(true);
    setError('');
    api.get(`/products/?${queryString}`, { signal, timeout: 55000 }).then(({ data }) => {
      if (signal.aborted) return;
      setProducts(data.results || data);
      setMeta({ count: data.count, next: data.next, previous: data.previous });
    }).catch(() => {
      if (!signal.aborted) setError('Could not load products. Please try again.');
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [queryString, retry]);
  const set = (key, value) => { const n = new URLSearchParams(params); value ? n.set(key, value) : n.delete(key); if (key !== 'page') n.delete('page'); setParams(n); };
  const clear = () => setParams({});
  const submitSearch = event => { event.preventDefault(); set('search', searchInput.trim()); };
  return <div className="wrap page shop-page">
    <div className="breadcrumbs">Home / Shop</div>
    <div className="shop-title">
      <div><h1>{c('shop.title', 'Medicines & wellness essentials')}</h1><p>{c('shop.description', 'Explore our catalog with clear pricing, stock, and prescription labels.')}</p></div>
      <button className="filter-mobile" onClick={() => setFiltersOpen(true)}><SlidersHorizontal/> Filters</button>
    </div>
    {coupon && <div className="coupon-reminder">Offer code <b>{coupon.toUpperCase()}</b> is saved for checkout. Eligible discounts are validated when you place your order. <Link to="/cart">View cart</Link></div>}
    <form className="shop-search" role="search" onSubmit={submitSearch}>
      <Search/><input value={searchInput} onChange={e => setSearchInput(e.target.value)} placeholder={c('shop.search_placeholder', 'Search medicine, salt, brand or wellness care')} aria-label="Search products"/>
      <button className="shop-search-submit" type="submit">{c('shop.search_button', 'Search')}</button>
      {searchInput && <button type="button" onClick={() => { setSearchInput(''); set('search', ''); }} title="Clear search" aria-label="Clear search"><X/></button>}
    </form>
    <div className="shop-layout">
      <Filters className={filtersOpen ? 'open' : ''} onClose={() => setFiltersOpen(false)} params={params} set={set} clear={clear} categories={categories} brands={brands}/>
      <section aria-live="polite">
        <div className="shop-results-bar"><b>{loading ? 'Loading…' : error ? 'Products unavailable' : `${meta.count ?? products.length} products${search ? ` matching “${search}”` : ''}`}</b><label>Sort <select value={params.get('ordering') || ''} onChange={e => set('ordering', e.target.value)}><option value="">Recommended</option><option value="price">Price: low to high</option><option value="-price">Price: high to low</option><option value="-rating">Top rated</option></select></label></div>
        {loading ? <div className="loading-grid">{[1,2,3,4,5,6].map(i => <div key={i}/>)}</div>
          : error ? <div className="empty"><p>{error}</p><button className="outline-btn" onClick={() => setRetry(attempt => attempt + 1)}>Try again</button></div>
            : products.length ? <><div className="product-grid shop-grid">{products.map(product => <ProductCard key={product.id} product={product}/>)}</div><nav className="pagination" aria-label="Product pages"><button className="outline-btn" disabled={!meta.previous} onClick={() => set('page', String(page - 1))}>Previous</button><span>Page {page}{meta.count ? ` of ${Math.ceil(meta.count / 12)}` : ''}</span><button className="outline-btn" disabled={!meta.next} onClick={() => set('page', String(page + 1))}>Next</button></nav></>
              : <div className="empty"><h2>No products found</h2><p>Try a broader search or remove one of the filters.</p><button className="outline-btn" onClick={clear}>Clear filters</button></div>}
      </section>
    </div>
  </div>;
}

function Filters({className,onClose,params,set,clear,categories,brands}) { return <aside className={`filters ${className}`}><div><h3><Filter size={18}/> Filters</h3><button className="close-filter" onClick={onClose}><X/></button></div><button className="clear" onClick={clear}>Clear all</button><fieldset><legend>Product type</legend>{[['','All products'],['otc','OTC medicine'],['rx','Prescription (Rx)'],['wellness','Wellness']].map(([v,l]) => <label key={l}><input type="radio" checked={(params.get('type') || '') === v} onChange={() => set('type',v)}/>{l}</label>)}</fieldset><fieldset><legend>Categories</legend>{categories.map(c => <label key={c.id}><input type="radio" name="cat" checked={params.get('category') === c.slug} onChange={() => set('category',c.slug)}/>{c.name}</label>)}</fieldset><fieldset><legend>Brands</legend>{brands.map(b => <label key={b.id}><input type="radio" name="brand" checked={params.get('brand') === b.slug} onChange={() => set('brand',b.slug)}/>{b.name}</label>)}</fieldset><fieldset><legend>Price range</legend><div className="price-filter"><input type="number" min="0" placeholder="Min" value={params.get('min_price') || ''} onChange={e => set('min_price',e.target.value)}/><input type="number" min="0" placeholder="Max" value={params.get('max_price') || ''} onChange={e => set('max_price',e.target.value)}/></div></fieldset></aside>; }
