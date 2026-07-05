/* ══════════════════════════════════════
   ARTNEST v3 – MAIN JS
══════════════════════════════════════ */

// ── Navbar scroll shadow ──────────────
const navbar = document.getElementById('navbar');
if (navbar) {
  window.addEventListener('scroll', () => {
    navbar.style.boxShadow = window.scrollY > 20 ? '0 4px 20px rgba(0,0,0,.10)' : '';
  }, { passive: true });
}

// ── Mobile menu ───────────────────────
function toggleMenu() {
  const nav = document.getElementById('navLinks');
  const ham = document.getElementById('hamburger');
  const isOpen = nav?.classList.toggle('open');
  ham?.classList.toggle('open', isOpen);
  document.body.classList.toggle('menu-open', isOpen);
  // ✅ FIXED: don't let the search bar stay open behind/under the drawer
  if (isOpen) document.getElementById('searchBar')?.classList.remove('active');
}
document.addEventListener('click', e => {
  const nav = document.getElementById('navLinks');
  const ham = document.getElementById('hamburger');
  if (nav?.classList.contains('open') && !nav.contains(e.target) && !ham?.contains(e.target)) {
    nav.classList.remove('open');
    ham?.classList.remove('open');
    document.body.classList.remove('menu-open');
  }
});

// ── Search bar ────────────────────────
document.getElementById('searchToggle')?.addEventListener('click', e => {
  e.preventDefault();
  e.stopPropagation();
  const bar = document.getElementById('searchBar');
  const willOpen = !bar?.classList.contains('active');
  bar?.classList.toggle('active', willOpen);
  if (willOpen) {
    bar.querySelector('input')?.focus();
    // ✅ FIXED: don't show the search bar and the mobile drawer at once
    document.getElementById('navLinks')?.classList.remove('open');
    document.getElementById('hamburger')?.classList.remove('open');
    document.body.classList.remove('menu-open');
  }
});
document.addEventListener('click', e => {
  const bar = document.getElementById('searchBar');
  const toggle = document.getElementById('searchToggle');
  if (bar?.classList.contains('active') && !bar.contains(e.target) && !toggle?.contains(e.target)) {
    bar.classList.remove('active');
  }
});

// ── Auto-dismiss flash messages ───────
setTimeout(() => {
  document.querySelectorAll('.flash').forEach(el => {
    el.style.transition = 'opacity .4s ease';
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 400);
  });
}, 4500);

// ── Scroll reveal ─────────────────────
const revealEls = document.querySelectorAll('.product-card,.category-card,.why-card,.service-card,.review-card,.value-card,.strip-card');
revealEls.forEach(el => {
  el.style.opacity = '0';
  el.style.transform = 'translateY(22px)';
  el.style.transition = 'opacity .5s ease, transform .5s ease';
});
function revealOnScroll() {
  revealEls.forEach(el => {
    if (el.getBoundingClientRect().top < window.innerHeight - 60) {
      el.style.opacity = '1';
      el.style.transform = 'translateY(0)';
    }
  });
}
window.addEventListener('scroll', revealOnScroll, { passive: true });
revealOnScroll();

// ── Add to cart feedback ──────────────
document.querySelectorAll('.add-btn').forEach(btn => {
  btn.addEventListener('click', function () {
    const orig = this.innerHTML;
    this.innerHTML = '<i class="fas fa-check"></i>';
    this.style.background = '#2e7d32';
    setTimeout(() => { this.innerHTML = orig; this.style.background = ''; }, 900);
  });
});

// ── Wishlist toggle ───────────────────
function toggleWishlist(pid, btn) {
  fetch(`/wishlist/toggle/${pid}`, { method: 'POST', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
    .then(r => r.json())
    .then(data => {
      btn.classList.toggle('active', data.status === 'added');
      btn.style.color = data.status === 'added' ? '#e91e63' : '#ccc';
      // Brief animation
      btn.style.transform = 'scale(1.3)';
      setTimeout(() => { btn.style.transform = ''; }, 200);
    })
    .catch(() => {});
}

// ── UPI copy ─────────────────────────
// ✅ FIXED: no longer relies on the implicit global `window.event`
// (unreliable/unsupported outside Chrome). The button is passed in
// directly via `this` from the onclick handler in the template.
window.copyUPI = function (id, btn) {
  const txt = document.getElementById(id)?.textContent?.trim();
  if (!txt) return;
  navigator.clipboard.writeText(txt).then(() => {
    if (!btn) return;
    const orig = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-check"></i> Copied!';
    btn.style.cssText = 'background:#16a34a;color:white;border-color:#16a34a';
    setTimeout(() => { btn.innerHTML = orig; btn.style.cssText = ''; }, 2000);
  }).catch(() => {});
};

// ── Star rating picker ────────────────
document.querySelectorAll('.star-inputs input').forEach(inp => {
  inp.addEventListener('change', () => {
    // Handled by CSS :checked ~ label selector
  });
});

// ── Admin sidebar ─────────────────────
window.toggleSidebar = function () {
  document.getElementById('adminSidebar')?.classList.toggle('open');
};

// ── Admin image preview ───────────────
window.previewImg = function (input) {
  const preview = document.getElementById('imgPreview');
  if (!preview || !input.files?.[0]) return;
  const reader = new FileReader();
  reader.onload = e => { preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`; };
  reader.readAsDataURL(input.files[0]);
};

// ── Qty controls (product detail) ─────
window.changeQty = function (delta, max) {
  const inp = document.getElementById('qtyInput');
  if (!inp) return;
  inp.value = Math.max(1, Math.min(max || 999, parseInt(inp.value) + delta));
};

