import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Layout from './components/Layout';
import ScrollToTop from './components/ScrollToTop';
import Home from './pages/Home';
import Shop from './pages/Shop';
import ProductDetail from './pages/ProductDetail';
import Cart from './pages/Cart';
import Checkout from './pages/Checkout';
import Auth from './pages/Auth';
import Account from './pages/Account';
import TrackOrder from './pages/TrackOrder';
import { Categories, CategoryDetail } from './pages/Categories';
import { About, Contact, Legal } from './pages/ContentPages';
import Unsubscribe from './pages/Unsubscribe';
import Admin from './pages/Admin';
import Wishlist from './pages/Wishlist';
import { getUser } from './services/auth';
import PageState, { PageErrorBoundary } from './components/PageState';
import './StorefrontMotion.css';

const StorePage = ({ children }) => <Layout>{children}</Layout>;

function CustomerPage({ children }) {
  const { pathname, search, hash } = useLocation();
  if (!getUser()) return <Navigate to="/auth" replace state={{ from: `${pathname}${search}${hash}` }}/>;
  return <StorePage>{children}</StorePage>;
}

export default function App() {
  const location = useLocation();

  return <>
    <ScrollToTop/>
    <PageErrorBoundary key={location.pathname}>
    <div className="route-transition" key={location.pathname}>
      <Routes location={location}>
        <Route path="/" element={<StorePage><Home/></StorePage>}/>
        <Route path="/shop" element={<StorePage><Shop/></StorePage>}/>
        <Route path="/product/:slug" element={<StorePage><ProductDetail/></StorePage>}/>
        <Route path="/categories" element={<StorePage><Categories/></StorePage>}/>
        <Route path="/category/:slug" element={<StorePage><CategoryDetail/></StorePage>}/>
        <Route path="/cart" element={<StorePage><Cart/></StorePage>}/>
        <Route path="/checkout" element={<CustomerPage><Checkout/></CustomerPage>}/>
        <Route path="/wishlist" element={<StorePage><Wishlist/></StorePage>}/>
        <Route path="/auth" element={<Auth/>}/>
        <Route path="/account" element={<CustomerPage><Account/></CustomerPage>}/>
        <Route path="/track-order" element={<StorePage><TrackOrder/></StorePage>}/>
        <Route path="/contact" element={<StorePage><Contact/></StorePage>}/>
        <Route path="/about" element={<StorePage><About/></StorePage>}/>
        <Route path="/privacy-policy" element={<StorePage><Legal contentKey="privacy-policy"/></StorePage>}/>
        <Route path="/terms" element={<StorePage><Legal contentKey="terms"/></StorePage>}/>
        <Route path="/unsubscribe/:token" element={<StorePage><Unsubscribe/></StorePage>}/>
        <Route path="/admin" element={<Admin/>}/>
        <Route path="*" element={<StorePage><PageState title="Page not found" error="This link may have moved."/></StorePage>}/>
      </Routes>
    </div>
    </PageErrorBoundary>
  </>;
}
