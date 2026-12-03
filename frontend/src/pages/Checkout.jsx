import { Banknote, CheckCircle2, CreditCard, LockKeyhole, MapPin, ShieldCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError } from '../services/api';
import { notifyCartCountChange } from '../services/storeState';
import PrescriptionUploadForm from '../components/PrescriptionUploadForm';
import PageState from '../components/PageState';
import usePageData from '../services/usePageData';

const emptyAddress = { full_name: '', phone: '', line1: '', line2: '', city: '', state: '', postal_code: '', country: 'India' };

function checkoutState(order) {
  const paid = order.payment_status === 'paid' || Boolean(order.payments?.some(payment => payment.status === 'success'));
  const closed = ['cancelled', 'delivered'].includes(order.status);
  return {
    ...order,
    pending: !paid && !closed && (order.status === 'pending_rx' || (order.rx_approval_required && !order.pharmacist_approved_at)),
    paid,
    rejected: order.status === 'cancelled' && order.status_note?.startsWith('Prescription rejected:'),
  };
}

let checkoutScript;
function loadRazorpay() {
  if (window.Razorpay) return Promise.resolve();
  if (checkoutScript) return checkoutScript;
  checkoutScript = new Promise((resolve, reject) => {
    const script = document.createElement('script');
    const fail = () => {
      clearTimeout(timer);
      script.remove();
      checkoutScript = undefined;
      reject(new Error('Razorpay Checkout could not load. Check your connection and try again.'));
    };
    const timer = window.setTimeout(fail, 12000);
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => { clearTimeout(timer); if (window.Razorpay) resolve(); else fail(); };
    script.onerror = fail;
    document.head.appendChild(script);
  });
  return checkoutScript;
}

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
  const [paymentMethod, setPaymentMethod] = useState('razorpay');
  const [finished, setFinished] = useState();
  const paymentConfig = usePageData('/config/');
  const [resumeError, setResumeError] = useState('');
  const [cartError, setCartError] = useState('');
  const [retryCart, setRetryCart] = useState(0);
  const [paymentError, setPaymentError] = useState('');
  const nav = useNavigate();
  const resumeId = searchParams.get('order');

  useEffect(() => {
    if (!resumeId || String(finished?.id) === resumeId) return undefined;
    const controller = new AbortController();
    setResumeError('');
    api.get(`/orders/${encodeURIComponent(resumeId)}/`, { signal: controller.signal })
      .then(({ data: order }) => setFinished(checkoutState(order)))
      .catch(error => { if (!controller.signal.aborted) setResumeError(endpointError(error)); });
    return () => controller.abort();
  }, [resumeId, finished?.id]);

  useEffect(() => {
    if (resumeId) return undefined;
    const controller = new AbortController();
    const options = { signal: controller.signal, timeout: 55000 };
    setCartError('');
    Promise.all([api.get('/cart/', options), api.get('/addresses/', options), api.get('/prescriptions/', options)])
      .then(([cartResponse, addressResponse, prescriptionResponse]) => {
        if (controller.signal.aborted) return;
        setCart(cartResponse.data.cart);
        setAddresses(addressResponse.data.results || addressResponse.data);
        setPrescriptions(prescriptionResponse.data.results || prescriptionResponse.data);
      })
      .catch(error => {
        if (error.response?.status === 401) nav('/auth', { state: { from: '/checkout' } });
        else if (!controller.signal.aborted) setCartError(endpointError(error));
      });
    return () => controller.abort();
  }, [nav, resumeId, retryCart]);

  const confirmPayment = async (order, receipt) => {
    setPaymentStarting(true);
    setPaymentError('');
    try {
      const { data } = await api.post('/payments/verify/', receipt);
      setPaymentReceipt(null);
      setFinished({ ...data.order, paid: true });
      toast.success('Payment verified successfully');
    } catch (error) {
      setFinished({ ...order, paid: false, paymentPending: true });
      setPaymentError(endpointError(error));
    } finally {
      setPaymentStarting(false);
    }
  };

  const pay = async order => {
    setPaymentStarting(true);
    setPaymentError('');
    try {
      await loadRazorpay();
      const { data } = await api.post('/payments/create-order/', { order_number: order.order_number }, { timeout: 40000 });
      let receivedReceipt = false;

      const checkout = new window.Razorpay({
        key: data.key,
        amount: data.amount,
        currency: data.currency,
        name: data.name || 'Hane Pharmacy',
        description: data.description || `Order ${order.order_number}`,
        order_id: data.razorpay_order_id,
        theme: { color: '#0F766E' },
        handler: response => {
          receivedReceipt = true;
          setPaymentReceipt(response);
          confirmPayment(order, response);
        },
        modal: {
          ondismiss: () => {
            if (receivedReceipt) return;
            toast('Payment was cancelled. You can retry from this page.');
            setFinished({ ...order, paid: false, paymentPending: true });
          },
        },
      });
      checkout.on('payment.failed', response => {
        setPaymentError(response.error?.description || 'Payment failed. You can retry from this page.');
        setFinished({ ...order, paid: false, paymentPending: true });
      });
      checkout.open();
    } catch (error) {
      setPaymentError(error.response || error.code ? endpointError(error) : error.message);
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
        const updated = checkoutState(order);
        setFinished(updated);
        if (!updated.pending && !updated.paid && order.status === 'placed' && order.pharmacist_approved_at && order.payment_method !== 'cash_on_delivery') {
          toast.success('Prescription approved. Opening secure payment…');
          setPaymentStarting(false);
          await payRef.current(order);
          return;
        }
        if (updated.rejected) {
          toast.error('The pharmacist could not approve this prescription. Check your email for next steps.');
          return;
        }
        if (!updated.pending) return;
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
  }, [finished?.id, finished?.pending, payRef]);

  const submit = async event => {
    event.preventDefault();
    if (!cart?.items.length) return;
    setPlacing(true);
    try {
      const { data: order } = await api.post('/orders/', {
        shipping_address: address,
        coupon_code: coupon,
        prescription_id: selectedRx || undefined,
        payment_method: paymentMethod,
      });
      window.sessionStorage.removeItem('hane:checkout-coupon');
      notifyCartCountChange(-cart.items.reduce((count, item) => count + item.quantity, 0));
      const result = checkoutState(order);
      setFinished(result);
      nav(`/checkout?order=${order.id}`, { replace: true });
      if (result.pending) {
        toast('Your order is awaiting pharmacist approval.');
      } else if (result.payment_method !== 'cash_on_delivery') {
        await pay(result);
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
    const cashOrder = finished.payment_method === 'cash_on_delivery';
    const approvedAwaitingPayment = !finished.paid && !cancelled && finished.status === 'placed' && finished.pharmacist_approved_at && !cashOrder;
    const paymentPending = !cashOrder && !waitingForPrescription && !cancelled && finished.status !== 'delivered' && !finished.paid;

    const handleRefresh = async () => {
      try {
        const { data: order } = await api.get(`/orders/${finished.id}/`);
        const updated = checkoutState(order);
        setFinished(updated);
        if (!updated.pending && !updated.paid && order.status === 'placed' && order.pharmacist_approved_at) {
          toast.success('Prescription approved! Opening payment...');
          await pay(updated);
        } else if (updated.pending) {
          toast('Still waiting for pharmacist approval...');
        }
      } catch {
        toast.error('Could not refresh. Try again.');
      }
    };

    return (
      <div className="wrap page confirmation">
        <CheckCircle2/>
        <h1>
          {waitingForPrescription
            ? 'Awaiting pharmacist approval'
            : prescriptionRejected ? 'Prescription not approved'
            : cancelled ? 'Order cancelled'
            : cashOrder ? 'Cash on delivery order confirmed'
            : finished.paid ? 'Payment successful'
            : approvedAwaitingPayment ? 'Prescription approved — pay now!'
            : 'Complete your payment'}
        </h1>
        <ol className="checkout-progress" aria-label="Checkout progress">
          <li aria-current={waitingForPrescription ? 'step' : undefined}>Review</li>
          {!cashOrder && <li aria-current={(paymentPending || approvedAwaitingPayment) ? 'step' : undefined}>Payment</li>}
          <li aria-current={!cancelled && (finished.paid || (cashOrder && !waitingForPrescription)) ? 'step' : undefined}>Confirmed</li>
        </ol>
        <p>
          Order <b>{finished.order_number}</b> has been created.{' '}
          {waitingForPrescription
            ? (finished.prescription_status === 'approved'
                ? 'Your prescription image is approved. A pharmacist is reviewing your order items.'
                : 'Your prescription is being reviewed. Click Refresh to check.')
            : prescriptionRejected
              ? 'The order was cancelled. Upload a clearer prescription and place a new order.'
              : cancelled
                ? 'Open tracking for the latest order details.'
                : cashOrder
                  ? (finished.paid ? 'Cash collection is confirmed.' : 'No online payment needed. Pay at delivery.')
                  : finished.paid
                    ? 'Your payment is confirmed.'
                    : approvedAwaitingPayment
                      ? 'Your prescription has been approved by the pharmacist. Complete your payment below.'
                      : 'Payment has not completed yet. Retry below to finish checkout.'}
        </p>
        <div className="confirmation-card">
          <span>Status</span>
          <b style={{color: approvedAwaitingPayment ? '#086a61' : undefined}}>
            {waitingForPrescription
              ? 'Pending pharmacist approval'
              : cancelled ? 'Cancelled'
              : finished.paid ? 'Paid successfully'
              : approvedAwaitingPayment ? 'Approved — ready to pay!'
              : cashOrder ? 'Cash due at delivery'
              : 'Awaiting payment'}
          </b>
          <span>Total</span>
          <b>Rs {Number(finished.total_amount).toFixed(2)}</b>
        </div>

        {prescriptionRejected && (
          <Link className="primary-btn" to="/account?tab=prescriptions">Upload another prescription</Link>
        )}
        {paymentError && (
          <p role="alert" style={{color:'#c0392b',padding:'12px',background:'#fdecea',borderRadius:'8px',marginTop:'8px'}}>
            {paymentError}
          </p>
        )}

        {/* Pay Now button — shows when approved or payment pending */}
        {(paymentPending || approvedAwaitingPayment) && (
          <button
            className="primary-btn"
            style={{fontSize:'17px', padding:'15px 30px', marginTop:'8px', background: '#086a61'}}
            disabled={paymentStarting}
            onClick={() => paymentReceipt ? confirmPayment(finished, paymentReceipt) : pay(finished)}
          >
            {paymentStarting
              ? 'Opening payment...'
              : paymentReceipt
                ? 'Check payment again'
                : 'Pay Rs ' + Number(finished.total_amount).toFixed(2) + ' with Razorpay'}
          </button>
        )}

        {/* Refresh button — shows while waiting for pharmacist */}
        {waitingForPrescription && (
          <button
            className="outline-btn"
            style={{marginTop:'10px', padding:'12px 24px'}}
            onClick={handleRefresh}
          >
            Refresh approval status
          </button>
        )}

        <Link className="primary-btn" to={`/track-order?order_id=${finished.order_number}`}>Track order</Link>
        <Link className="text-link" to="/shop">Continue shopping</Link>
      </div>
    );
  }

  if (resumeError) return <div className="wrap page empty"><h1>Could not open this order</h1><p>{resumeError}</p><Link to="/account?tab=orders">View your orders</Link></div>;
  if (resumeId || !cart) return <PageState title={cartError ? 'Checkout unavailable' : 'Loading checkout'} error={cartError} retry={() => setRetryCart(value => value + 1)}/>;
  if (!cart.items.length) {
    return <div className="wrap page empty"><h1>Your cart is empty</h1><Link className="primary-btn" to="/shop">Shop products</Link></div>;
  }

  const hasPrescriptionItem = cart.items.some(item => item.product.product_type === 'rx');
  const cashAvailable = paymentConfig.data?.cash_on_delivery_enabled === true;
  const razorpayUnavailable = paymentConfig.data?.payment_enabled === false;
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
              <PrescriptionUploadForm
                onUploaded={prescription => {
                  setPrescriptions(current => [prescription, ...current.filter(item => item.id !== prescription.id)]);
                  setSelectedRx(String(prescription.id));
                }}
              />
              <Link to="/account?tab=prescriptions" className="text-link">Manage prescriptions</Link>
            </section>
          )}
          <section className="checkout-card">
            <h2><CreditCard/> Payment</h2>
            <fieldset className="payment-choices">
              <legend>Choose a payment method</legend>
              <label className={paymentMethod === 'razorpay' ? 'selected' : ''}>
                <input type="radio" name="payment_method" value="razorpay" checked={paymentMethod === 'razorpay'} onChange={() => setPaymentMethod('razorpay')}/>
                <CreditCard size={18}/><span><strong>Razorpay</strong><small>{razorpayUnavailable ? 'Currently unavailable' : paymentConfig.data?.payment_test_mode ? 'Sandbox · no real charge' : 'Pay securely online'}</small></span>
              </label>
              {cashAvailable && <label className={paymentMethod === 'cash_on_delivery' ? 'selected' : ''}>
                <input type="radio" name="payment_method" value="cash_on_delivery" checked={paymentMethod === 'cash_on_delivery'} onChange={() => setPaymentMethod('cash_on_delivery')}/>
                <Banknote size={18}/><span><strong>Cash on delivery</strong><small>Pay when your order arrives</small></span>
              </label>}
            </fieldset>
            {paymentConfig.error && <button type="button" className="text-link" onClick={paymentConfig.retry}>Recheck Razorpay availability</button>}
            {paymentMethod === 'razorpay' && <div className="secure-line"><LockKeyhole/> Your payment details are handled by Razorpay.</div>}
          </section>
          <button className="primary-btn wide" disabled={placing || paymentStarting || (paymentMethod === 'razorpay' && razorpayUnavailable)}>
            {placing
              ? 'Creating secure order…'
              : hasPrescriptionItem
                ? 'Submit for pharmacist review'
                : paymentMethod === 'cash_on_delivery' ? 'Place cash on delivery order' : 'Place order & pay with Razorpay'}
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
