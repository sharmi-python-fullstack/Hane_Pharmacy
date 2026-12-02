import { Cross, Leaf } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Logo({ compact = false }) {
  return <Link to="/" className="logo" aria-label="Hane Pharmacy home"><span className="logo-mark"><Cross size={20}/><Leaf size={18}/></span>{!compact && <span><b>hane</b><small>PHARMACY</small></span>}</Link>;
}
