import { ArrowRight, HeartPulse } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import PageState from '../components/PageState';
import ProductCard, { imageFor } from '../components/ProductCard';
import usePageData from '../services/usePageData';

const results = data => data?.results || data || [];

export function Categories() {
  const { data, error, retry } = usePageData('/categories/');
  if (!data) return <PageState title={error ? 'Categories unavailable' : 'Loading categories'} error={error} retry={retry}/>;
  return <div className="wrap page">
    <div className="breadcrumbs"><Link to="/">Home</Link> / Categories</div>
    <h1>Shop by health need</h1>
    <p className="lead">Find personal care and wellness products by category.</p>
    <div className="category-page-grid">{results(data).map(category => (
      <Link key={category.id} to={`/category/${category.slug}`}>
        <img src={imageFor(category)} alt="" loading="lazy"/>
        <div><HeartPulse/><h2>{category.name}</h2><p>{category.description}</p><span>Explore <ArrowRight/></span></div>
      </Link>
    ))}</div>
    {results(data).length === 0 && <p>Categories will appear here when the store adds them.</p>}
  </div>;
}

export function CategoryDetail() {
  const { slug } = useParams();
  const category = usePageData(`/categories/${encodeURIComponent(slug)}/`);
  const products = usePageData(`/products/?category=${encodeURIComponent(slug)}`);
  if (!category.data) return <PageState title={category.error ? 'Category unavailable' : 'Loading category'} error={category.error} retry={category.retry}/>;

  return <div className="wrap page">
    <div className="breadcrumbs"><Link to="/categories">Categories</Link> / {category.data.name}</div>
    <div className="category-hero">
      <img src={imageFor(category.data)} alt=""/>
      <div><h1>{category.data.name}</h1><p>{category.data.description}</p></div>
    </div>
    {products.error ? <div role="alert"><p>{products.error}</p><button className="outline-btn" onClick={products.retry}>Retry products</button></div> :
      products.data ? <div className="product-grid shop-grid">{results(products.data).map(product => <ProductCard product={product} key={product.id}/>)}</div> :
      <p role="status">Loading products…</p>}
    {products.data && results(products.data).length === 0 && <p>No active products in this category yet.</p>}
    {products.data?.next && <Link className="outline-btn" to={`/shop?category=${encodeURIComponent(slug)}`}>See all products in this category <ArrowRight size={16}/></Link>}
  </div>;
}
