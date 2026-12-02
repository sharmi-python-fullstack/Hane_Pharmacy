import { BarChart3, Boxes, Edit3, FileText, Image, LayoutDashboard, Mail, MessageCircle, Package, Plus, RefreshCw, ShieldCheck, Trash2, Users } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import api, { endpointError, getAll } from '../services/api';
import { getUser } from '../services/auth';
import './AdminEditor.css';

const configs = {
  products: { label: 'Products', icon: Package, fields: ['name', 'sku', 'price', 'stock_quantity', 'product_type'], sample: { name: 'New wellness product', sku: 'HANE-NEW', price: 99, mrp: 125, stock_quantity: 25, product_type: 'otc', description: 'Product description', image_url: 'https://placehold.co/600x600/ECFDF5/0F766E?text=Hane+Care', active_salt_ids: [] } },
  salts: { label: 'Active salts', icon: ShieldCheck, fields: ['name', 'slug', 'common_uses'], sample: { name: 'New active salt', common_uses: 'Managed safety note', safety_notes: 'Confirm interactions with a pharmacist.' } },
  categories: { label: 'Categories', icon: Boxes, fields: ['name', 'slug', 'is_active', 'sort_order'], sample: { name: 'New category', description: 'Category description', image_url: 'https://placehold.co/900x500/ECFDF5/0F766E?text=Hane', icon: 'HeartPulse', is_active: true } },
  brands: { label: 'Brands', icon: Image, fields: ['name', 'slug', 'offer_text', 'is_featured'], sample: { name: 'New brand', logo_url: 'https://placehold.co/360x180/ECFDF5/0F766E?text=Brand', offer_text: 'Up to 10% off', is_featured: true } },
  banners: { label: 'Hero banners', icon: Image, fields: ['title', 'subtitle', 'cta_label', 'is_active'], sample: { title: 'New Hane offer', subtitle: 'Editable banner text', cta_label: 'Shop now', cta_url: '/shop', image_url: 'https://placehold.co/1600x650/ECFDF5/0F766E?text=Hane+Offer', background_color: '#ECFDF5', is_active: true } },
  'product-images': { label: 'Product gallery', icon: Image, fields: ['product', 'image_url', 'alt_text', 'sort_order'], sample: { product: '', image_url: '', alt_text: '', sort_order: 0 } },
  content: { label: 'CMS content', icon: FileText, fields: ['key', 'page', 'title', 'is_published'], sample: { key: 'new-page-block', page: 'global', title: 'Editable title', body: 'Editable text', data: {}, is_published: true } },
  coupons: { label: 'Coupons', icon: Mail, fields: ['code', 'description', 'flat_off', 'percentage_off', 'is_active'], sample: { code: 'NEW10', description: 'New offer', percentage_off: 10, flat_off: 0, min_order_value: 500, is_active: true } },
  users: { label: 'Customers & roles', icon: Users, fields: ['email', 'first_name', 'role', 'is_email_verified'], sample: {} },
  'newsletter-subscribers': { label: 'Newsletter', icon: Mail, fields: ['email', 'is_active', 'created_at'], sample: {} },
  payments: { label: 'Payments', icon: BarChart3, fields: ['razorpay_order_id', 'razorpay_payment_id', 'amount', 'status'], sample: {} },
  contact: { label: 'Contact messages', icon: Mail, fields: ['name', 'email', 'subject', 'is_resolved'], sample: {} },
  'chat-logs': { label: 'Customer conversations', icon: MessageCircle, fields: ['created_at', 'user', 'question', 'answer', 'intent'], sample: {}, readOnly: true },
  orders: { label: 'Orders', icon: Package, fields: ['order_number', 'user_email', 'status', 'total_amount'], sample: {} },
};
const tabs = ['products', 'product-images', 'salts', 'categories', 'brands', 'banners', 'content', 'coupons', 'orders', 'prescriptions', 'payments', 'users', 'newsletter-subscribers', 'contact', 'chat-logs'];
const list = data => data?.results || data || [];
const keyFor = (resource, row) => ['products', 'categories', 'brands', 'salts', 'content'].includes(resource) ? (row.slug || row.key) : row.id;
const hiddenEditorFields = new Set(['id', 'created_at', 'updated_at', 'image', 'logo', 'avatar']);
const longTextFields = new Set(['body', 'description', 'usage_instructions', 'warnings', 'message', 'answer', 'question', 'admin_note']);

export default function Admin() {
  const nav = useNavigate();
  const [tab, setTab] = useState('dashboard');
  const [dashboard, setDashboard] = useState();
  const [rows, setRows] = useState([]);
  const [editor, setEditor] = useState(null);
  const [raw, setRaw] = useState('');
  const [draft, setDraft] = useState({});
  const [nestedDraft, setNestedDraft] = useState({});
  const [editorMode, setEditorMode] = useState('fields');
  const [prescriptions, setPrescriptions] = useState([]);
  const config = configs[tab];
  const pharmacist = getUser()?.role === 'pharmacist';
  const load = async () => {
    try {
      if (tab === 'dashboard') { setDashboard((await api.get('/dashboard/')).data); return; }
      if (tab === 'prescriptions') { setPrescriptions(await getAll('/prescriptions/')); return; }
      setRows(await getAll(`/${tab}/`));
    } catch (error) { toast.error(endpointError(error)); }
  };
  useEffect(() => { if (!['admin', 'pharmacist'].includes(getUser()?.role)) nav('/auth'); else if (pharmacist && !['dashboard', 'orders', 'prescriptions'].includes(tab)) setTab('prescriptions'); else load(); }, [tab]);
  const openEditor = row => {
    const initial = row || config.sample;
    setEditor(row || null);
    setDraft(initial);
    setNestedDraft(Object.fromEntries(Object.entries(initial).filter(([, value]) => value !== null && typeof value === 'object').map(([key, value]) => [key, JSON.stringify(value, null, 2)])));
    setRaw(JSON.stringify(initial, null, 2));
    setEditorMode('fields');
  };
  const buildDraft = () => {
    const payload = { ...draft };
    for (const [key, value] of Object.entries(nestedDraft)) payload[key] = JSON.parse(value);
    return payload;
  };
  const showJsonEditor = () => {
    try { setRaw(JSON.stringify(buildDraft(), null, 2)); setEditorMode('json'); }
    catch { toast.error('Fix the structured JSON fields before switching editors.'); }
  };
  const showFieldEditor = () => {
    try {
      const parsed = JSON.parse(raw);
      setDraft(parsed);
      setNestedDraft(Object.fromEntries(Object.entries(parsed).filter(([, value]) => value !== null && typeof value === 'object').map(([key, value]) => [key, JSON.stringify(value, null, 2)])));
      setEditorMode('fields');
    } catch { toast.error('Enter valid JSON before switching to the form editor.'); }
  };
  const save = async () => {
    try {
      const payload = editorMode === 'json' ? JSON.parse(raw) : buildDraft();
      const id = editor ? keyFor(tab, editor) : null;
      if (editor) await api.patch(`/${tab}/${id}/`, payload); else await api.post(`/${tab}/`, payload);
      toast.success(editor ? 'Saved changes' : 'Created record'); setEditor(null); setRaw(''); load();
    } catch (error) { toast.error(error instanceof SyntaxError ? 'Enter valid JSON in every structured field.' : endpointError(error)); }
  };
  const remove = async row => {
    if (!window.confirm(`Delete this ${config.label.slice(0, -1)}?`)) return;
    try { await api.delete(`/${tab}/${keyFor(tab, row)}/`); toast.success('Deleted'); load(); } catch (error) { toast.error(endpointError(error)); }
  };
  const review = async (prescription, decision) => {
    try { await api.post(`/prescriptions/${prescription.id}/review/`, { status: decision, pharmacist_notes: decision === 'approved' ? 'Approved by Hane pharmacist.' : 'Please upload a clearer valid prescription.' }); toast.success(`Prescription ${decision}`); load(); } catch (error) { toast.error(endpointError(error)); }
  };
  const approveOrder = async order => {
    try { await api.post(`/orders/${order.id}/approve_prescription/`); toast.success('Order prescription approved.'); load(); } catch (error) { toast.error(endpointError(error)); }
  };
  return <div className="admin-shell">
    <aside className="admin-side"><div><b>HANE</b><small>OPERATIONS</small></div><button onClick={() => setTab('dashboard')} className={tab === 'dashboard' ? 'active' : ''}><LayoutDashboard/> Dashboard</button>{tabs.filter(key => !pharmacist || ['orders', 'prescriptions'].includes(key)).map(key => { const Icon = configs[key]?.icon || ShieldCheck; return <button key={key} onClick={() => setTab(key)} className={tab === key ? 'active' : ''}><Icon/>{configs[key]?.label || 'Rx approval'}</button>; })}</aside>
    <main className="admin-main"><header><div><span className="eyebrow">HANE PHARMACY ADMIN</span><h1>{tab === 'dashboard' ? 'Operations overview' : tab === 'prescriptions' ? 'Pharmacist prescription queue' : config.label}</h1></div><div><button className="outline-btn" onClick={load}><RefreshCw/> Refresh</button>{!pharmacist && config?.sample && Object.keys(config.sample).length > 0 && <button className="primary-btn" onClick={() => openEditor(null)}><Plus/> Create</button>}</div></header>{tab === 'dashboard' ? <Dashboard data={dashboard}/> : tab === 'prescriptions' ? <PrescriptionQueue rows={prescriptions} review={review}/> : <Manager config={config} rows={rows} edit={openEditor} remove={remove} pharmacist={pharmacist} approveOrder={approveOrder}/>}</main>
    {raw && (
      <div className="editor-overlay">
        <section>
          <header>
            <h2>{editor ? 'Edit' : 'Create'} {config.label}</h2>
            <button onClick={() => setRaw('')}>×</button>
          </header>
          <p>Manage text, prices, flags, and image URLs in the form. Uploaded files are managed through Django admin.</p>
          <div className="editor-mode">
            <button className={editorMode === 'fields' ? 'active' : ''} disabled={editorMode === 'fields'} onClick={showFieldEditor}>Form fields</button>
            <button className={editorMode === 'json' ? 'active' : ''} disabled={editorMode === 'json'} onClick={showJsonEditor}>Advanced JSON</button>
          </div>
          {editorMode === 'json' ? (
            <textarea value={raw} onChange={event => setRaw(event.target.value)} />
          ) : (
            <div className="editor-fields">
              {Object.entries(draft)
                .filter(([field]) => !hiddenEditorFields.has(field))
                .map(([field, value]) => (
                  <label className="editor-field" key={field}>
                    <span>{field.replaceAll('_', ' ')}</span>
                    {value !== null && typeof value === 'object' ? (
                      <textarea
                        rows={5}
                        value={nestedDraft[field] ?? JSON.stringify(value, null, 2)}
                        onChange={event => setNestedDraft(current => ({ ...current, [field]: event.target.value }))}
                      />
                    ) : typeof value === 'boolean' ? (
                      <input
                        type="checkbox"
                        checked={value}
                        onChange={event => setDraft(current => ({ ...current, [field]: event.target.checked }))}
                      />
                    ) : longTextFields.has(field) ? (
                      <textarea
                        rows={4}
                        value={value ?? ''}
                        onChange={event => setDraft(current => ({ ...current, [field]: event.target.value }))}
                      />
                    ) : (
                      <input
                        type={typeof value === 'number' || field === 'product' ? 'number' : 'text'}
                        value={value ?? ''}
                        onChange={event => setDraft(current => ({
                          ...current,
                          [field]: typeof value === 'number' || field === 'product'
                            ? (event.target.value === '' ? '' : Number(event.target.value))
                            : event.target.value,
                        }))}
                      />
                    )}
                    {(field === 'image_url' || field === 'logo_url') && typeof value === 'string' && value && (
                      <img
                        className="editor-image-preview"
                        src={value}
                        alt="Image preview"
                        onError={event => { event.currentTarget.style.display = 'none'; }}
                      />
                    )}
                  </label>
                ))}
            </div>
          )}
          <div>
            <button className="outline-btn" onClick={() => setRaw('')}>Cancel</button>
            <button className="primary-btn" onClick={save}>Save record</button>
          </div>
        </section>
      </div>
    )}
  </div>;
}

function Dashboard({ data }) {
  if (!data) return <div className="loading-product"/>;
  return <><div className="metric-grid">{[['Revenue', `₹${Number(data.revenue).toFixed(2)}`], ['Orders', data.orders], ['Customers', data.customers], ['Low stock', data.low_stock.length]].map(([label, value]) => <article key={label}><span>{label}</span><b>{value}</b></article>)}</div><section className="admin-card"><h2>Demand forecast — next 30 days</h2><div className="forecast">{data.forecast.map(item => <div key={item.product}><span style={{ height: `${Math.min(100, 20 + item.forecast_next_30_days * 8)}%` }}/><b>{item.forecast_next_30_days}</b><small>{item.product}</small></div>)}</div></section><section className="admin-card"><h2>Low stock alerts</h2>{data.low_stock.length ? <div className="admin-table">{data.low_stock.map(product => <p key={product.id}><b>{product.name}</b><span>{product.stock_quantity} units left</span></p>)}</div> : <p>All active products have healthy stock.</p>}</section></>;
}

function Manager({ config, rows, edit, remove, pharmacist, approveOrder }) {
  return <section className="admin-card"><p className="admin-hint">{config.readOnly ? 'Review customer conversations saved from the website chatbot.' : 'Manage records directly from the store database.'}</p><div className="table-scroll"><table><thead><tr>{config.fields.map(field => <th key={field}>{field.replaceAll('_', ' ')}</th>)}<th>Actions</th></tr></thead><tbody>{rows.map(row => <tr key={row.id || row.slug || row.key}>{config.fields.map(field => <td key={field}>{typeof row[field] === 'object' ? JSON.stringify(row[field]) : String(row[field] ?? '—')}</td>)}<td>{!pharmacist && !config.readOnly && config.label !== 'Payments' && <><button onClick={() => edit(row)} aria-label="Edit"><Edit3 size={16}/></button><button className="danger" onClick={() => remove(row)} aria-label="Delete"><Trash2 size={16}/></button></>}{config.label === 'Orders' && row.status === 'pending_rx' && <button onClick={() => approveOrder(row)}>Approve order Rx</button>}</td></tr>)}</tbody></table></div>{!rows.length && <p>No records here yet.</p>}</section>;
}

function PrescriptionQueue({ rows, review }) {
  return <section className="admin-card"><p>Approve or reject prescriptions after a qualified pharmacist validates the image and medicine list.</p><div className="rx-queue">{rows.map(prescription => <article key={prescription.id}><img src={prescription.image} alt="Prescription"/><div><b>Customer prescription</b><span className={`status ${prescription.status}`}>{prescription.status}</span><p>{prescription.ocr_text || 'No OCR text extracted.'}</p><small>{prescription.parsed_medicines?.map(item => item.name).join(', ')}</small></div>{prescription.status === 'pending' && <div><button className="primary-btn" onClick={() => review(prescription, 'approved')}>Approve</button><button className="outline-btn" onClick={() => review(prescription, 'rejected')}>Reject</button></div>}</article>)}</div></section>;
}
