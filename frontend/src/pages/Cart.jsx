import { AlertTriangle, ArrowRight, Minus, Plus, ShieldAlert, ShoppingCart, Trash2, Upload } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';
import { imageFor } from '../components/ProductCard';
import { notifyCartCountChange } from '../services/storeState';
import PageState from '../components/PageState';

const withCartItems = (cart, items) => {
  const updatedItems = items.map(item => ({
    ...item,
    subtotal: (Number(item.product.price) * item.quantity).toFixed(2),
  }));
  return {
    ...cart,
    items: updatedItems,
    subtotal: updatedItems.reduce((sum, item) => sum + Number(item.subtotal), 0).toFixed(2),
  };
};

export default function Cart() {
  const [cart, setCart] = useState();
  const [safety, setSafety] = useState();
  const [loadError, setLoadError] = useState('');
  const nav = useNavigate();

  const load = async () => {
    try {
      const { data } = await api.get('/cart/', { timeout: 55000 });
      setLoadError('');
      setCart(data.cart);
      setSafety(data.safety);
    } catch (error) {
      if (error.response?.status === 401) nav('/auth', { state: { from: '/cart' } });
      else setLoadError(endpointError(error));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const adjust = async (item, quantity) => {
    if (quantity < 1) return remove(item);

    const delta = quantity - item.quantity;
    const items = cart.items.map(current => current.id === item.id ? { ...current, quantity } : current);
    setCart(withCartItems(cart, items));
    notifyCartCountChange(delta);
    try {
      await api.patch(`/cart/items/${item.id}/`, { quantity });
    } catch (error) {
      toast.error(endpointError(error));
      notifyCartCountChange(-delta);
      await load();
    }
  };

  const remove = async item => {
    const items = cart.items.filter(current => current.id !== item.id);
    setCart(withCartItems(cart, items));
    notifyCartCountChange(-item.quantity);
    try {
      await api.delete(`/cart/items/${item.id}/`);
      toast.success('Removed from cart');
    } catch (error) {
      toast.error(endpointError(error));
      notifyCartCountChange(item.quantity);
      await load();
    }
  };

  if (!cart) return <PageState title={loadError ? 'Cart unavailable' : 'Loading your cart'} error={loadError} retry={load}/>;
  const rx = cart.items.some(item => item.product.product_type === 'rx');

  return (
    <div className="wrap page cart-page">
      <div className="breadcrumbs">Home / Cart</div>
      <h1>Your care cart</h1>
      {!cart.items.length ? (
        <div className="empty">
          <ShoppingCart size={50}/>
          <h2>Your cart is waiting</h2>
          <p>Add medicines or wellness essentials to continue.</p>
          <Link className="primary-btn" to="/shop">Explore shop <ArrowRight/></Link>
        </div>
      ) : (
        <div className="cart-layout">
          <section className="cart-items">
            {cart.items.map(item => (
              <article className="cart-item" key={item.id}>
                <img src={imageFor(item.product)} alt={item.product.name}/>
                <div>
                  <Link to={`/product/${item.product.slug}`}><h3>{item.product.name}</h3></Link>
                  <p>{item.product.brand_name} · {item.product.pack_size}</p>
                  {item.product.product_type === 'rx' && <span className="rx-inline">Rx prescription required</span>}
                  <strong>₹{Number(item.product.price).toFixed(2)}</strong>
                </div>
                <div className="cart-controls">
                  <div>
                    <button aria-label={`Decrease ${item.product.name} quantity`} onClick={() => adjust(item, item.quantity - 1)}><Minus/></button>
                    <b>{item.quantity}</b>
                    <button aria-label={`Increase ${item.product.name} quantity`} onClick={() => adjust(item, item.quantity + 1)}><Plus/></button>
                  </div>
                  <button className="remove" onClick={() => remove(item)}><Trash2 size={16}/> Remove</button>
                </div>
              </article>
            ))}
          </section>
          <aside className="cart-summary">
            <h2>Order summary</h2>
            <p><span>Items ({cart.items.reduce((count, item) => count + item.quantity, 0)})</span><b>₹{Number(cart.subtotal).toFixed(2)}</b></p>
            <p><span>Estimated shipping</span><b>{Number(cart.subtotal) >= 499 ? 'Free' : '₹49.00'}</b></p>
            <hr/>
            <p className="total"><span>Subtotal</span><b>₹{Number(cart.subtotal).toFixed(2)}</b></p>
            <Link className="primary-btn wide" to="/checkout">Proceed to checkout <ArrowRight/></Link>
            <small>Taxes are calculated at checkout. Prescription products need pharmacist approval.</small>
          </aside>
        </div>
      )}
      {safety && (safety.duplicate_active_ingredients.length || safety.interactions.length) && (
        <section className="safety-panel">
          <div><ShieldAlert/><h2>Medicine safety check</h2></div>
          {safety.duplicate_active_ingredients.length > 0 && <p><AlertTriangle/> Duplicate active ingredients: {safety.duplicate_active_ingredients.join(', ')}.</p>}
          {safety.interactions.map((interaction, index) => <p key={index}><AlertTriangle/> <b>{interaction.severity}</b>: {interaction.message}</p>)}
          <small>{safety.disclaimer}</small>
        </section>
      )}
      {rx && (
        <section className="rx-upload-card">
          <Upload/>
          <div><h2>Prescription needed</h2><p>Upload your prescription from My Account, then choose it at checkout. Payment for Rx orders opens after pharmacist approval.</p></div>
          <Link className="outline-btn" to="/account?tab=prescriptions">Upload prescription</Link>
        </section>
      )}
    </div>
  );
}
