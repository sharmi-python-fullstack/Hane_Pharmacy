export const getUser = () => { try { return JSON.parse(localStorage.getItem('hane_user') || 'null'); } catch { return null; } };
export const saveSession = ({ user, tokens }) => { localStorage.setItem('hane_user', JSON.stringify(user)); localStorage.setItem('hane_access', tokens.access); localStorage.setItem('hane_refresh', tokens.refresh); window.dispatchEvent(new Event('hane:auth')); };
export const clearSession = () => { localStorage.removeItem('hane_user'); localStorage.removeItem('hane_access'); localStorage.removeItem('hane_refresh'); window.dispatchEvent(new Event('hane:auth')); };
