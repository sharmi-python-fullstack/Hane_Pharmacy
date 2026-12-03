"""Patch Checkout.jsx to add Pay Now and Refresh buttons"""
import os

filepath = os.path.join(
    os.path.dirname(__file__), '..', 'frontend', 'src', 'pages', 'Checkout.jsx'
)
filepath = os.path.normpath(filepath)

with open(filepath, encoding='utf-8') as f:
    content = f.read()

# Find the block to replace - search for unique anchor
old_block_start = '\n  if (finished) {'
old_block_end = '\n  if (resumeError)'

start_idx = content.find(old_block_start)
end_idx = content.find(old_block_end)

if start_idx == -1 or end_idx == -1:
    print('ERROR: Could not find block to replace')
    print('start_idx:', start_idx, 'end_idx:', end_idx)
    exit(1)

new_block = """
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
"""

new_content = content[:start_idx] + new_block + content[end_idx:]

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)

print('Checkout.jsx patched successfully!')
print(f'File: {filepath}')
