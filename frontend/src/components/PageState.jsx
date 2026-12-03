import { Component } from 'react';
import { Link } from 'react-router-dom';

export default function PageState({ title, error, retry }) {
  return <div className="wrap page empty" role={error ? 'alert' : 'status'}>
    <h1>{title}</h1>
    {error ? <><p>{error}</p><div className="page-recovery-actions">
      {retry && <button className="primary-btn" type="button" onClick={retry}>Try again</button>}
      <Link className="outline-btn" to="/shop">Browse the shop</Link>
    </div></> : <div className="loading-product" aria-hidden="true"/>}
  </div>;
}

export class PageErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (this.state.failed) return <PageState title="This page could not open" error="Reload this page or return to the shop." retry={() => window.location.reload()}/>;
    return this.props.children;
  }
}
