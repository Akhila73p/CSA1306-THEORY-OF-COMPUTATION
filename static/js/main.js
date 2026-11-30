/* ============================================================
   OrderFlow - Core Application Client Scripts
   Matches exact reference design from UI Reference Document
   ============================================================ */

'use strict';

// ---- Auth Check with Resilient Session & Local Storage Sync ----
async function checkAuth() {
  let user = null;
  const localUserStr = localStorage.getItem('orderflow_user');

  try {
    const res = await fetch('/api/auth/me', { credentials: 'include' });
    if (res.ok) {
      const data = await res.json();
      user = data.user || data;
      if (user && user.id) {
        localStorage.setItem('orderflow_user', JSON.stringify(user));
      }
    }
  } catch (e) {
    console.warn('Auth check fetch warning:', e);
  }

  // Fallback to local storage if server cookie was transient
  if (!user && localUserStr) {
    try {
      const parsed = JSON.parse(localUserStr);
      if (parsed && (parsed.id || parsed.full_name || parsed.email)) {
        user = parsed;
      }
    } catch (_) {}
  }

  if (user) {
    const headerName = document.getElementById('header-user-name');
    if (headerName && user.full_name) {
      headerName.textContent = user.full_name.split(' ')[0] + ' ⌵';
    }
    return user;
  }

  // Neither cookie nor local user found - redirect to login
  window.location.href = '/login.html';
  return null;
}

// ---- Currency Formatter (INR ₹) ----
function formatCurrency(amount) {
  if (amount == null || isNaN(amount)) return '₹0';
  return '₹' + Number(amount).toLocaleString('en-IN', { maximumFractionDigits: 0 });
}

// ---- Date Formatters ----
function formatDate(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}

function formatDateTime(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

// ---- Status Badges ----
function getStatusBadge(status) {
  const s = (status || '').toLowerCase().replace(/ /g, '_');
  let label = (status || '').replace(/_/g, ' ');
  label = label.charAt(0).toUpperCase() + label.slice(1);

  if (s === 'delivered') return `<span class="badge badge-delivered">Delivered</span>`;
  if (s === 'shipped') return `<span class="badge badge-shipped">Shipped</span>`;
  if (s === 'processing') return `<span class="badge badge-processing">Processing</span>`;
  if (s === 'exception' || s === 'cancelled') return `<span class="badge badge-exception">${s === 'exception' ? 'Exception' : 'Cancelled'}</span>`;
  if (s === 'confirmed') return `<span class="badge badge-confirmed">Confirmed</span>`;
  if (s === 'payment_verified') return `<span class="badge badge-payment_verified">Payment Verified</span>`;
  return `<span class="badge badge-placed">${label || 'Placed'}</span>`;
}

// ---- Toast Notifications ----
function showToast(message, type = 'info', duration = 3500) {
  let container = document.getElementById('toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toast-container';
    container.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:9999;display:flex;flex-direction:column;gap:10px;';
    document.body.appendChild(container);
  }

  const toast = document.createElement('div');
  const bg = type === 'success' ? '#10B981' : type === 'error' ? '#EF4444' : type === 'warning' ? '#F59E0B' : '#6D28D9';
  toast.style.cssText = `background:${bg};color:#fff;padding:12px 20px;border-radius:10px;font-size:0.88rem;box-shadow:0 8px 24px rgba(0,0,0,0.18);display:flex;align-items:center;gap:10px;animation:fadeIn 0.25s ease;`;
  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

// ---- Global Header Builder ----
function buildHeaderHTML(userName) {
  if (!userName) {
    try {
      const u = JSON.parse(localStorage.getItem('orderflow_user') || '{}');
      userName = u.full_name ? u.full_name.split(' ')[0] : 'User';
    } catch (_) {
      userName = 'User';
    }
  }
  return `
    <header class="global-header">
      <div class="brand-section">
        <a href="dashboard.html" class="brand-logo">
          <svg viewBox="0 0 24 24"><path d="M7 18c-1.1 0-1.99.9-1.99 2S5.9 22 7 22s2-.9 2-2-.9-2-2-2zM1 2v2h2l3.6 7.59-1.35 2.45c-.16.28-.25.61-.25.96 0 1.1.9 2 2 2h12v-2H7.42c-.14 0-.25-.11-.25-.25l.03-.12.9-1.63h7.45c.75 0 1.41-.41 1.75-1.03l3.58-6.49c.08-.14.12-.31.12-.48 0-.55-.45-1-1-1H5.21l-.94-2H1zm16 16c-1.1 0-1.99.9-1.99 2s.89 2 1.99 2 2-.9 2-2-.9-2-2-2z"/></svg>
          OrderFlow
        </a>
        <div class="brand-divider"></div>
        <span class="brand-subtitle">E-Commerce Order Management &amp; Workflow Validation</span>
      </div>

      <div class="header-right">
        <div class="search-bar-wrap">
          <span class="search-icon">🔍</span>
          <input type="text" id="global-search-input" placeholder="Search Order ID, Customer, Product..."/>
        </div>

        <button class="notification-btn" aria-label="Notifications" title="Notifications">
          🔔
          <span class="notification-dot"></span>
        </button>

        <a href="profile.html" class="user-profile-pill">
          <div class="user-avatar-circle">👤</div>
          <span id="header-user-name">${userName} ⌵</span>
        </a>
      </div>
    </header>
  `;
}

// ---- Sidebar Builder ----
function buildSidebarHTML(activePage) {
  const navItems = [
    { page: 'dashboard',          icon: '🏠', label: 'Dashboard' },
    { page: 'place_order',        icon: '🛒', label: 'Place Order' },
    { page: 'product_management', icon: '🏷️', label: 'Product Management' },
    { page: 'my_orders',          icon: '📦', label: 'My Orders' },
    { page: 'track_order',        icon: '📍', label: 'Track Order' },
    { page: 'workflow',           icon: '🔀', label: 'Workflow Validation' },
    { page: 'analytics',          icon: '📊', label: 'Analytics' },
    { page: 'profile',            icon: '👤', label: 'Profile' },
  ];

  const items = navItems.map(item => `
    <a class="sidebar-link${activePage === item.page ? ' active' : ''}" href="${item.page}.html">
      <span class="icon">${item.icon}</span>
      <span>${item.label}</span>
    </a>
  `).join('');

  return `
    <aside class="sidebar">
      <div class="sidebar-nav">
        ${items}
        <button class="sidebar-link" id="logout-btn" style="background:none;width:100%;text-align:left;margin-top:auto;">
          <span class="icon">🚪</span>
          <span>Logout</span>
        </button>
      </div>

      <!-- 3D Purple Shopping Bag Graphic Matching Reference Image -->
      <div class="sidebar-bag-graphic">
        <svg class="sidebar-bag-svg" viewBox="0 0 160 160" fill="none">
          <ellipse cx="80" cy="148" rx="60" ry="8" fill="#0D0317" opacity="0.4"/>
          <path d="M42 60L30 140H130L118 60H42Z" fill="url(#bagGrad)"/>
          <path d="M42 60L54 140H106L118 60H42Z" fill="url(#bagLight)" opacity="0.3"/>
          <path d="M60 60V42C60 31 69 22 80 22C91 22 100 31 100 42V60" stroke="#E9D5FF" stroke-width="6" stroke-linecap="round"/>
          <defs>
            <linearGradient id="bagGrad" x1="30" y1="60" x2="130" y2="140" gradientUnits="userSpaceOnUse">
              <stop stop-color="#9333EA"/>
              <stop offset="1" stop-color="#581C87"/>
            </linearGradient>
            <linearGradient id="bagLight" x1="80" y1="60" x2="80" y2="140" gradientUnits="userSpaceOnUse">
              <stop stop-color="#C084FC"/>
              <stop offset="1" stop-color="#7E22CE"/>
            </linearGradient>
          </defs>
        </svg>
      </div>
    </aside>

    <!-- Logout Confirmation Modal Matching Page 13 Screenshot -->
    <div class="modal-overlay" id="logout-modal">
      <div class="modal-card">
        <button class="modal-close-btn" id="logout-close-x">✕</button>
        <div style="width:64px;height:64px;background:#EDE9FE;color:#6D28D9;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:2rem;margin:0 auto 16px;">
          ⎋
        </div>
        <h3 style="font-size:1.35rem;font-weight:700;color:#111827;margin-bottom:8px;">Logout Confirmation</h3>
        <p style="font-size:0.92rem;color:#6B7280;margin-bottom:28px;">
          Are you sure you want to logout from <strong style="color:#5B21B6;">OrderFlow</strong>?
        </p>
        <div style="display:flex;gap:12px;justify-content:center;">
          <button class="btn btn-outline" id="logout-cancel" style="min-width:120px;">✕ Cancel</button>
          <button class="btn btn-primary" id="logout-confirm" style="min-width:120px;">⎋ Logout</button>
        </div>
      </div>
    </div>
  `;
}

// ---- Setup Logout Modal ----
function setupLogout() {
  const logoutBtn = document.getElementById('logout-btn');
  const logoutModal = document.getElementById('logout-modal');
  const cancelBtn = document.getElementById('logout-cancel');
  const closeX = document.getElementById('logout-close-x');
  const confirmBtn = document.getElementById('logout-confirm');

  if (!logoutModal) return;

  if (logoutBtn) {
    logoutBtn.addEventListener('click', () => {
      logoutModal.classList.add('open');
    });
  }
  if (cancelBtn) {
    cancelBtn.addEventListener('click', () => {
      logoutModal.classList.remove('open');
    });
  }
  if (closeX) {
    closeX.addEventListener('click', () => {
      logoutModal.classList.remove('open');
    });
  }
  logoutModal.addEventListener('click', (e) => {
    if (e.target === logoutModal) logoutModal.classList.remove('open');
  });
  if (confirmBtn) {
    confirmBtn.addEventListener('click', async () => {
      try {
        await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
      } catch (_) {}
      localStorage.removeItem('orderflow_user');
      window.location.href = '/login.html';
    });
  }
}

// ---- Global Search Listener ----
function setupGlobalSearch() {
  const searchInput = document.getElementById('global-search-input');
  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const q = searchInput.value.trim();
        if (q) {
          window.location.href = `track_order.html?id=${encodeURIComponent(q)}`;
        }
      }
    });
  }
}

// ---- Auto Init on Content Loaded ----
document.addEventListener('DOMContentLoaded', () => {
  // Inject Header if container exists
  const headerPlaceholder = document.getElementById('header-placeholder');
  if (headerPlaceholder) {
    headerPlaceholder.outerHTML = buildHeaderHTML();
  }

  // Inject Sidebar if container exists
  const sidebarPlaceholder = document.getElementById('sidebar-placeholder');
  if (sidebarPlaceholder) {
    const page = sidebarPlaceholder.dataset.page || '';
    sidebarPlaceholder.outerHTML = buildSidebarHTML(page);
  }

  setupLogout();
  setupGlobalSearch();
});
