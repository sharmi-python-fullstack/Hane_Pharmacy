import { Suspense, lazy, useEffect } from 'react';
import { Navigate, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import Layout from './components/Layout';
import ScrollToTop from './components/ScrollToTop';
import PageState, { PageErrorBoundary } from './components/PageState';
import { clearSession, getUser } from './services/auth';
import './StorefrontMotion.css';

// Lazy-load all page-level components for fast initial load
const Home         = lazy(() => import('./pages/Home'));
const Shop         = lazy(() => import('./pages/Shop'));
const ProductDetail= lazy(() => import('./pages/ProductDetail'));
const Cart         = lazy(() => import('./pages/Cart'));
const Checkout     = lazy(() => import('./pages/Checkout'));
const Auth         = lazy(() => import('./pages/Auth'));
const Account      = lazy(() => import('./pages/Account'));
const TrackOrder   = lazy(() => import('./pages/TrackOrder'));
const Wishlist     = lazy(() => import('./pages/Wishlist'));
const Admin        = lazy(() => import('./pages/Admin'));
const Unsubscribe  = lazy(() => import('./pages/Unsubscribe'));
const Categories   = lazy(() => import('./pages/Categories').then(m => ({ default: m.Categories })));
const CategoryDetail = lazy(() => import('./pages/Categories').then(m => ({ default: m.CategoryDetail })));
const About        = lazy(() => import('./pages/ContentPages').then(m => ({ default: m.About })));
const Contact      = lazy(() => import('./pages/ContentPages').then(m => ({ default: m.Contact })));
const Legal        = lazy(() => import('./pages/ContentPages').then(m => ({ default: m.Legal })));

// Minimal spinner shown while a lazy page chunk is loading
const PageLoader = () => (
  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '60vh' }}>
    <div style={{ width: 40, height: 40, border: '4px solid #e0ede9', borderTopColor: '#086a61', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }}/>
    <style>{`@keyframes spin { to { transform: rotate(360deg) } }`}</style>
  </div>
);

function RouteFrame({ children }) {
  const { pathname } = useLocation();
  return (
    <PageErrorBoundary key={pathname}>
      <Suspense fallback={<PageLoader />}>
        <div className="route-transition">{children}</div>
      </Suspense>
    </PageErrorBoundary>
  );
}

function Storefront() {
  return <Layout><RouteFrame><Outlet/></RouteFrame></Layout>;
}

function CustomerPage() {
  const { pathname, search, hash } = useLocation();
  if (!getUser()) return <Navigate to="/auth" replace state={{ from: `${pathname}${search}${hash}` }}/>;
  return <Outlet/>;
}

export default function App() {
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const signOutExpiredSession = () => {
      if (!getUser()) return;
      clearSession();
      if (location.pathname !== '/auth') {
        navigate('/auth', { replace: true, state: { from: `${location.pathname}${location.search}${location.hash}` } });
      }
    };
    window.addEventListener('hane:logout', signOutExpiredSession);
    return () => window.removeEventListener('hane:logout', signOutExpiredSession);
  }, [location.pathname, location.search, location.hash, navigate]);

  return <>
    <ScrollToTop/>
    <Routes>
      <Route element={<Storefront/>}>
        <Route index element={<Home/>}/>
        <Route path="shop" element={<Shop/>}/>
        <Route path="product/:slug" element={<ProductDetail/>}/>
        <Route path="categories" element={<Categories/>}/>
        <Route path="category/:slug" element={<CategoryDetail/>}/>
        <Route path="wishlist" element={<Wishlist/>}/>
        <Route path="track-order" element={<TrackOrder/>}/>
        <Route path="contact" element={<Contact/>}/>
        <Route path="about" element={<About/>}/>
        <Route path="privacy-policy" element={<Legal contentKey="privacy-policy"/>}/>
        <Route path="terms" element={<Legal contentKey="terms"/>}/>
        <Route path="unsubscribe/:token" element={<Unsubscribe/>}/>
        <Route element={<CustomerPage/>}>
          <Route path="cart" element={<Cart/>}/>
          <Route path="checkout" element={<Checkout/>}/>
          <Route path="account" element={<Account/>}/>
        </Route>
        <Route path="*" element={<PageState title="Page not found" error="This link may have moved."/>}/>
      </Route>
      <Route path="auth" element={<RouteFrame><Auth/></RouteFrame>}/>
      <Route path="admin" element={<RouteFrame><Admin/></RouteFrame>}/>
    </Routes>
  </>;
}
