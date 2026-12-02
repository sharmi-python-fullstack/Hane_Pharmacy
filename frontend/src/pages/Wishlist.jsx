import { Heart, ShoppingBag } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ProductCard from '../components/ProductCard';
import { getSavedProducts } from '../services/storeState';
import './Wishlist.css';

export default function Wishlist() {
  const [products, setProducts] = useState(getSavedProducts);

  useEffect(() => {
    const refresh = () => setProducts(getSavedProducts());
    window.addEventListener('hane:wishlist-updated', refresh);
    return () => window.removeEventListener('hane:wishlist-updated', refresh);
  }, []);

  return (
    <div className="wrap page saved-products">
      <span className="eyebrow"><Heart size={15} /> YOUR COLLECTION</span>
      <h1>Saved products</h1>
      {products.length ? (
        <div className="product-grid">
          {products.map(product => <ProductCard key={product.id} product={product} />)}
        </div>
      ) : (
        <div className="empty">
          <Heart size={48} />
          <h2>No saved products yet</h2>
          <p>Tap the heart on a product to keep it here.</p>
          <Link className="primary-btn" to="/shop"><ShoppingBag size={18} /> Browse products</Link>
        </div>
      )}
    </div>
  );
}
