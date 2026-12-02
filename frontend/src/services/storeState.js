const WISHLIST_KEY = 'hane_saved_products';

export function notifyCartCountChange(delta) {
  window.dispatchEvent(new CustomEvent('hane:cart-updated', { detail: delta }));
}

export function getSavedProducts() {
  const saved = localStorage.getItem(WISHLIST_KEY);
  if (!saved) return [];
  const products = JSON.parse(saved);
  return Array.isArray(products) ? products : [];
}

export function isProductSaved(productId) {
  return getSavedProducts().some(product => String(product.id) === String(productId));
}

export function toggleSavedProduct(product) {
  const saved = getSavedProducts();
  const exists = saved.some(item => String(item.id) === String(product.id));
  const updated = exists
    ? saved.filter(item => String(item.id) !== String(product.id))
    : [product, ...saved];
  localStorage.setItem(WISHLIST_KEY, JSON.stringify(updated));
  window.dispatchEvent(new Event('hane:wishlist-updated'));
  return !exists;
}
