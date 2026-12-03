import { Cross, Leaf } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Logo({ compact = false, size = 'normal' }) {
  const iconSize = size === 'large' ? 26 : 20;
  const leafSize = size === 'large' ? 24 : 18;
  const className = size === 'large' ? 'logo logo-large' : 'logo';
  
  return <Link to="/" className={className} aria-label="Hane Pharmacy home"><span className="logo-mark"><Cross size={iconSize}/><Leaf size={leafSize}/></span>{!compact && <span><b>hane</b><small>PHARMACY</small></span>}</Link>;
}
