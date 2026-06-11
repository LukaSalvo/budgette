/* ── Thème ──────────────────────────────────────────────────────────────────── */
(function () {
  const stored = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', stored);
})();

function themeBtnLabel(theme) {
  return theme === 'dark' ? 'Jour' : 'Nuit';
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
  const btn = document.getElementById('themeBtn');
  if (btn) btn.textContent = themeBtnLabel(next);
}

document.addEventListener('DOMContentLoaded', () => {
  const stored = localStorage.getItem('theme') || 'light';
  const btn = document.getElementById('themeBtn');
  if (btn) btn.textContent = themeBtnLabel(stored);

  // Chart.js accordé à la DA « Grand Livre »
  if (window.Chart) {
    Chart.defaults.font.family = "'Spline Sans Mono', monospace";
    Chart.defaults.font.size = 11;
  }

  // Auto-dismiss flashes
  document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => el.style.opacity = '0', 3500);
    setTimeout(() => el.remove(), 3800);
  });
  document.querySelectorAll('.flash-close').forEach(btn => {
    btn.addEventListener('click', () => btn.closest('.flash').remove());
  });
});

/* ── Modale de solde ───────────────────────────────────────────────────────── */
function openBalanceModal() {
  document.getElementById('balanceModal')?.classList.add('open');
}
function closeBalanceModal() {
  document.getElementById('balanceModal')?.classList.remove('open');
}

/* ── Confirmation de suppression ───────────────────────────────────────────── */
function confirmDelete(formId) {
  if (confirm('Supprimer cette transaction ?')) {
    document.getElementById(formId)?.submit();
  }
}

/* ── Couleurs de catégories (alignées sur app.py) ──────────────────────────── */
const CAT_COLORS = {
  'Alimentation': '#3E7C4F',
  'Logement':     '#3D5A80',
  'Transport':    '#C98A2D',
  'Santé':        '#C03B21',
  'Loisirs':      '#6E5A9E',
  'Vêtements':    '#B65C7E',
  'Éducation':    '#2E7E78',
  'Abonnements':  '#C36A33',
  'Restaurants':  '#8A8F3C',
  'Autre':        '#6F6A5E',
};

/* ── Défauts graphiques (thème encre & papier) ─────────────────────────────── */
function chartDefaults() {
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  return {
    grid:   dark ? 'rgba(237,230,209,.07)' : 'rgba(28,33,28,.08)',
    tick:   dark ? '#767661' : '#8E8873',
    bg:     dark ? '#1A1F18' : '#FAF6EB',
    ink:    dark ? '#EDE6D1' : '#1C211C',
    accent: dark ? 'rgba(121,196,155,.8)' : 'rgba(30,90,65,.8)',
    danger: dark ? 'rgba(224,106,76,.85)' : 'rgba(192,59,33,.8)',
  };
}

/* ── Format monétaire ──────────────────────────────────────────────────────── */
function fmt(n) {
  return new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' }).format(n);
}
