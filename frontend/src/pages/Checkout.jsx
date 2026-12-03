import { CheckCircle2, CreditCard, LockKeyhole, MapPin, ShieldCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';
import { notifyCartCountChange } from '../services/storeState';
import PrescriptionUploadForm from '../components/PrescriptionUploadForm';

const emptyAddress = { full_name: '', phone: '', line1: '', line2: '', city: '', state: '', postal_code: '', country: 'India' };

export default function Checkout() {
  const [cart, setCart] = useState();
  const [addresses, setAddresses] = useState([]);
  const [prescriptions, setPrescriptions] = useState([]);
  const [address, setAddress] = useState(emptyAddress);
  const [searchParams] = useSearchParams();
  const [coupon, setCoupon] = useState(() => (searchParams.get('coupon') || window.sessionStorage.getItem('hane:checkout-coupon') || '').toUpperCase());
  const [selectedRx, setSelectedRx] = useState('');
  const [placing, setPlacing] = useState(false);
  const [paymentStarting, setPaymentStarting] = useState(false);
  const [paymentReceipt, setPaymentReceipt] = useState(null);
  const [finished, setFinished] = useState();
  const [paymentConfig, setPaymentConfig] = useState(null);
  const [resumeError, setResumeError] = useState('');
  const nav = useNavigate();
  const resumeId = searchParams.get('order');

  useEffect(() => {
    let active = true;
    api.get('/config/').then(({ data }) => { if (active) setPaymentConfig(data); })
      .catch(() => { if (active) setPaymentConfig({ payment_enabled: false }); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!resumeId || String(finished?.id) === resumeId) return undefined;
    const controller = new AbortController();
    setResumeError('');
    api.get(`/orders/${encodeURIComponent(resumeId)}/`, { signal: controller.signal })
      .then(({ data: order }) => setFinished({
        ...order,
        pending: order.status === 'pending_rx',
        paid: order.payments?.some(payment => payment.status === 'success'),
        rejected: order.status_note?.startsWith('Prescription rejected:'),
      }))
      .catch(error => { if (!controller.signal.aborted) setResumeError(endpointError(error)); });
    return () => controller.abort();
  }, [resumeId, finished?.id]);

  useEffect(() => {
    let active = true;
    Promise.all([api.get('/cart/'), api.get('/addresses/'), api.get('/prescriptions/')])
      .then(([cartResponse, addressResponse, prescriptionResponse]) => {
        if (!active) return;
        setCart(cartResponse.data.cart);
        setAddresses(addressResponse.data.results || addressResponse.data);
        setPrescriptions(prescriptionResponse.data.results || prescriptionResponse.data);
      })
      .catch(error => {
        if (error.response?.status === 401) nav('/auth', { state: { from: '/checkout' } });
        else toast.error(endpointError(error));
      });
    return () => { active = false; };
  }, [nav]);

  const loadRazorpay = () => new Promise(resolve => {
    if (window.Razorpay) return resolve(true);
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => resolve(Boolean(window.Razorpay));
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });

  const confirmPayment = async (order, receipt) => {
    setPaymentStarting(true);
    try {
      const { data } = await api.post('/payments/verify/', receipt);
      setPaymentReceipt(null);
      setFinished({ ...data.order, paid: true });
      toast.success('Payment verified successfully');
    } catch (error) {
      setFinished({ ...order, paid: false, paymentPending: true });
      toast.error(endpointError(error));
    } finally {
      setPaymentStarting(false);
    }
  };

  const pay = async order => {
    setPaymentStarting(true);
    try {
      const { data } = await api.post('/payments/create-order/', { order_number: order.order_number });
      if (!await loadRazorpay()) throw new Error('Razorpay checkout could not load. Check your connection and retry.');

      const checkout = new window.Razorpay({
        key: data.key,
        amount: data.amount,
        currency: data.currency,
        name: data.name,
        description: data.description,
        order_id: data.razorpay_order_id,
        theme: { color: '#0F766E' },
        handler: response => {
          setPaymentReceipt(response);
          confirmPayment(order, response);
        },
        modal: {
          ondismiss: () => {
            toast('Payment was cancelled. You can retry from this page.');
            setFinished({ ...order, paid: false, paymentPending: true });
          },
        },
      });
      checkout.on('payment.failed', response => {
        toast.error(response.error?.description || 'Payment failed. You can retry from this page.');
        setFinished({ ...order, paid: false, paymentPending: true });
      });
      checkout.open();
    } catch (error) {
      toast.error(error.response ? endpointError(error) : error.message);
      setFinished({ ...order, paid: false, paymentPending: true });
    } finally {
      setPaymentStarting(false);
    }
  };

  const payRef = useRef(pay);
  payRef.current = pay;

  useEffect(() => {
    if (!finished?.pending || !finished.id) return undefined;
    let active = true;
    let timeoutId;
    let errorNotified = false;
    const checkReview = async () => {
      try {
        const { data: order } = await api.get(`/orders/${finished.id}/`);
        if (!active) return;
        if (order.status === 'placed' && order.pharmacist_approved_at) {
          setFinished({ ...order, pending: false, paymentPending: true });
          toast.success('Prescription approved. Opening secure payment…');
          await payRef.current(order);
          return;
        }
        if (order.status === 'cancelled' && order.status_note?.startsWith('Prescription rejected:')) {
          setFinished({ ...order, pending: false, rejected: true });
          toast.error('The pharmacist could not approve this prescription. Check your email for next steps.');
          return;
        }
        if (order.status !== 'pending_rx') {
          setFinished({ ...order, pending: false, paid: order.payments?.some(payment => payment.status === 'success') });
          return;
        }
      } catch (error) {
        if (!active) return;
        if (!errorNotified) {
          toast.error(`Could not check review status: ${endpointError(error)}`);
          errorNotified = true;
        }
      }
      if (active) timeoutId = window.setTimeout(checkReview, 5000);
    };
    timeoutId = window.setTimeout(checkReview, 5000);
    return () => {
      active = false;
      window.clearTimeout(timeoutId);
    };
  }, [finished?.id, finished?.pending]);

  const submit = async event => {
    event.preventDefault();
    if (!cart?.items.length) return;
    setPlacing(true);
    try {
      const requiresPrescription = cart.items.some(item => item.product.product_type === 'rx');
      const { data: order } = await api.post('/orders/', {
        shipping_address: address,
        coupon_code: coupon,
        prescription_id: selectedRx || undefined,
      });
      window.sessionStorage.removeItem('hane:checkout-coupon');
      notifyCartCountChange(-cart.items.reduce((count, item) => count + item.quantity, 0));
      if (requiresPrescription && order.status === 'pending_rx') {
        setFinished({ ...order, pending: true });
        nav(`/checkout?order=${order.id}`, { replace: true });
        toast('Your order is awaiting pharmacist approval.');
      } else {
        await pay(order);
      }
    } catch (error) {
      toast.error(endpointError(error));
    } finally {
      setPlacing(false);
    }
  };

  if (finished) {
    const waitingForPrescription = Boolean(finished.pending);
    const prescriptionRejected = Boolean(finished.rejected);
    const cancelled = finished.status === 'cancelled';
    const paymentPending = !waitingForPrescription && !cancelled && !finished.paid;
    return (
      <div className="wrap page confirmation">
        <CheckCircle2/>
        <h1>{waitingForPrescription ? 'Prescription review started' : prescriptionRejected ? 'Prescription not approved' : cancelled ? 'Order cancelled' : finished.paid ? 'Payment successful' : 'Complete your payment'}</h1>
        <p>
          Order <b>{finished.order_number}</b> has been created.{' '}
          {waitingForPrescription
            ? 'This page will check for the pharmacist’s decision. We will also email you with the result.'
            : prescriptionRejected
              ? 'The pending order was cancelled and its reserved stock released. Upload a clearer current prescription and place a new order.'
            : cancelled ? 'Open tracking for the latest order details.' : finished.paid
              ? 'Your payment is confirmed.'
              : 'Payment has not completed yet. Retry below to finish checkout.'}
        </p>
        <div className="confirmation-card">
          <span>Status</span>
          <b>{waitingForPrescription ? 'Pending pharmacist approval' : cancelled ? 'Cancelled' : finished.paid ? 'Paid successfully' : 'Awaiting payment'}</b>
          <span>Total</span>
          <b>₹{Number(finished.total_amount).toFixed(2)}</b>
        </div>
        {prescriptionRejected && <Link className="primary-btn" to="/account?tab=prescriptions">Upload another prescription</Link>}
        {paymentPending && (
          <button className="primary-btn" disabled={paymentStarting || !paymentConfig?.payment_enabled} onClick={() => paymentReceipt ? confirmPayment(finished, paymentReceipt) : pay(finished)}>
            {paymentStarting ? 'Working…' : paymentReceipt ? 'Check payment again' : 'Pay with Razorpay'}
          </button>
        )}
        <Link className="primary-btn" to={`/track-order?order_id=${finished.order_number}`}>Track order</Link>
        <Link className="text-link" to="/shop">Continue shopping</Link>
      </div>
    );
  }

  if (resumeError) return <div className="wrap page empty"><h1>Could not open this order</h1><p>{resumeError}</p><Link to="/account?tab=orders">View your orders</Link></div>;
  if (resumeId || !cart) return <div className="wrap page"><div className="loading-product"/></div>;
  if (!cart.items.length) {
    return <div className="wrap page empty"><h1>Your cart is empty</h1><Link className="primary-btn" to="/shop">Shop products</Link></div>;
  }

  const hasPrescriptionItem = cart.items.some(item => item.product.product_type === 'rx');
  return (
    <div className="wrap page checkout">
      <div>
        <div className="breadcrumbs">Cart / Checkout</div>
        <h1>Secure checkout</h1>
        <form onSubmit={submit}>
          <section className="checkout-card">
            <h2><MapPin/> Delivery address</h2>
            {addresses.length > 0 && (
              <select onChange={event => {
                const selectedAddress = addresses.find(item => item.id === Number(event.target.value));
                if (selectedAddress) setAddress(selectedAddress);
              }}>
                <option value="">Use a saved address or enter a new one</option>
                {addresses.map(item => <option key={item.id} value={item.id}>{item.label}: {item.line1}, {item.city}</option>)}
              </select>
            )}
            <div className="address-grid">
              {[
                ['full_name', 'Full name'],
                ['phone', 'Phone number'],
                ['line1', 'Address line 1'],
                ['line2', 'Address line 2 (optional)'],
                ['city', 'City'],
                ['state', 'State'],
                ['postal_code', 'PIN code'],
                ['country', 'Country'],
              ].map(([key, label]) => (
                <input
                  required={key !== 'line2'}
                  key={key}
                  placeholder={label}
                  value={address[key] || ''}
                  onChange={event => setAddress({ ...address, [key]: event.target.value })}
                />
              ))}
            </div>
          </section>
          {hasPrescriptionItem && (
            <section className="checkout-card">
              <h2><ShieldCheck/> Prescription approval</h2>
              <p>Select the prescription that covers the Rx item(s). Payment starts only after pharmacist approval.</p>
              <select required value={selectedRx} onChange={event => setSelectedRx(event.target.value)}>
                <option value="">Select uploaded prescription</option>
                {prescriptions.map(item => <option value={item.id} key={item.id}>{item.created_at.slice(0, 10)} — {item.status}</option>)}
              </select>
              <PrescriptionUploadForm onUploaded={prescription => {
                setPrescriptions(current => [prescription, ...current.filter(item => item.id !== prescription.id)]);
                setSelectedRx(String(prescription.id));
              }}/>
              <Link to="/account?tab=prescriptions" className="text-link">Manage prescriptions</Link>
            </section>
          )}
          <section className="checkout-card">
            <h2><CreditCard/> Payment</h2>
            <p>{paymentConfig?.payment_test_mode ? 'Razorpay Test Mode is enabled. Test payments do not charge real money.' : 'Secure payment opens in Razorpay Checkout.'}</p>
            {paymentConfig?.payment_enabled === false && <p role="alert">Payments are unavailable. Contact the store team to enable Razorpay.</p>}
            <div className="secure-line"><LockKeyhole/> Your payment details are handled by Razorpay.</div>
          </section>
          <button className="primary-btn wide" disabled={placing || paymentStarting || !paymentConfig?.payment_enabled}>
            {placing ? 'Creating secure order…' : hasPrescriptionItem ? 'Submit for pharmacist review' : 'Place order & pay securely'}
          </button>
        </form>
      </div>
      <aside className="checkout-summary">
        <h2>Order summary</h2>
        {cart.items.map(item => <p key={item.id}><span>{item.product.name} × {item.quantity}</span><b>₹{Number(item.subtotal).toFixed(2)}</b></p>)}
        <div className="coupon-input"><input value={coupon} onChange={event => setCoupon(event.target.value.toUpperCase())} placeholder="Coupon code"/><span>Try CARE10</span></div>
        <hr/>
        <p><span>Subtotal</span><b>₹{Number(cart.subtotal).toFixed(2)}</b></p>
        <p><span>Shipping</span><b>{Number(cart.subtotal) >= 499 ? 'Free' : '₹49.00'}</b></p>
        <small>Tax, coupon savings, and final total appear in your confirmation.</small>
      </aside>
    </div>
  );
}
