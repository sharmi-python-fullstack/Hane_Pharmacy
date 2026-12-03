import { Heart, Plus, ShieldCheck, Star } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useEffect, useState } from 'react';
import api, { API_URL, endpointError } from '../services/api';
import { getUser } from '../services/auth';
import { isProductSaved, notifyCartCountChange, toggleSavedProduct } from '../services/storeState';
import './CatalogNotes.css';

const fallback = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="500" height="500"><rect width="100%" height="100%" fill="#ecfdf5"/><text x="50%" y="50%" text-anchor="middle" dominant-baseline="middle" fill="#0f766e" font-family="Arial" font-weight="bold" font-size="28">Hane Care</text></svg>');
export const imageFor = (item) => {
  const image = item?.image_url || item?.image;
  if (!image) return fallback;
  return image.startsWith('/media/') ? new URL(image, API_URL).toString() : image;
};

export default function ProductCard({ product, compact = false }) {
  const nav = useNavigate();
  const [saved, setSaved] = useState(() => isProductSaved(product.id));
  useEffect(() => {
    const syncSaved = () => setSaved(isProductSaved(product.id));
    window.addEventListener('hane:wishlist-updated', syncSaved);
    return () => window.removeEventListener('hane:wishlist-updated', syncSaved);
  }, [product.id]);
  const add = async (buyNow = false) => {
    if (!getUser()) return nav('/auth', buyNow ? { state: { from: '/checkout' } } : undefined);
    notifyCartCountChange(1);
    try { await api.post('/cart/', { product_id: product.id, quantity: 1 }); toast.success(`${product.name} added to cart`); if (buyNow) nav('/checkout'); }
    catch (err) { notifyCartCountChange(-1); toast.error(endpointError(err)); }
  };
  const discount = Number(product.discount_percent || 0);
  return <article className={`product-card ${compact ? 'compact' : ''}`}>
    <Link className="product-image-wrap" to={`/product/${product.slug}`}>
      <img src={imageFor(product)} alt={product.name} onError={e => { e.currentTarget.onerror = null; e.currentTarget.src = fallback; }}/>
      {product.product_type === 'rx' && <span className="rx-badge"><ShieldCheck size={13}/> Rx</span>}
    </Link>
    <button type="button" className={`wish ${saved ? 'is-saved' : ''}`} onClick={() => {
      const isSaved = toggleSavedProduct(product);
      setSaved(isSaved);
      toast.success(isSaved ? 'Added to saved products' : 'Removed from saved products');
    }} aria-label={saved ? 'Remove from saved products' : 'Save product'} aria-pressed={saved}><Heart size={17}/></button>
    <div className="product-info"><div className="rating">{Number(product.review_count) > 0 ? <><Star size={13} fill="currentColor"/> {product.rating} <span>({product.review_count})</span></> : <span>No reviews yet</span>}</div>{product.is_demo && <span className="demo-listing-label">Demo catalog listing</span>}<Link to={`/product/${product.slug}`} className="product-name">{product.name}</Link><p className="muted line-clamp">{product.brand_name || 'Hane trusted'} · {product.pack_size || product.strength}</p><div className="price-row"><strong>₹{Number(product.price).toFixed(2)}</strong>{Number(product.mrp) > Number(product.price) && <><s>₹{Number(product.mrp).toFixed(0)}</s><em>{discount}% off</em></>}</div>{product.is_demo && <p className="demo-catalog-note">Demo price and stock; verify before sale.</p>}<button className="add-btn" onClick={() => add(false)} disabled={!product.stock_quantity || product.is_demo}><Plus size={16}/>{product.stock_quantity && !product.is_demo ? 'Add' : 'Unavailable'}</button>{!compact && <button className="buy-link" disabled={!product.stock_quantity || product.is_demo} onClick={() => add(true)}>Buy now</button>}{product.source_url && <a className="product-attribution" href={product.source_url} target="_blank" rel="noreferrer">Open Beauty Facts entry · ODbL 1.0 · {product.image_license}</a>}</div>
  </article>;
}
