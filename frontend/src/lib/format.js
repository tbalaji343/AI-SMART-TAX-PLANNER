export function formatINR(value, { decimals = 0 } = {}) {
  const num = Number(value ?? 0);
  if (!Number.isFinite(num)) return '₹0';
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatINRCompact(value) {
  const num = Number(value ?? 0);
  if (!Number.isFinite(num)) return '₹0';
  const abs = Math.abs(num);
  const sign = num < 0 ? '-' : '';
  if (abs >= 1e7) return `${sign}₹${(abs / 1e7).toFixed(2)} Cr`;
  if (abs >= 1e5) return `${sign}₹${(abs / 1e5).toFixed(2)} L`;
  if (abs >= 1e3) return `${sign}₹${(abs / 1e3).toFixed(1)}K`;
  return `${sign}₹${Math.round(abs)}`;
}

export function formatDateTime(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}

export const EMPLOYMENT_LABELS = {
  salaried_private: 'Salaried (Private Sector)',
  salaried_govt: 'Salaried (Government)',
  self_employed: 'Self-Employed / Business',
  pensioner: 'Pensioner / Retired',
};

export const RESIDENTIAL_LABELS = {
  resident: 'Resident Indian',
  rnor: 'Resident but Not Ordinarily Resident (RNOR)',
  non_resident: 'Non-Resident Indian (NRI)',
};

export const INDIAN_CITIES = [
  'Bengaluru',
  'Mumbai',
  'Delhi',
  'Hyderabad',
  'Chennai',
  'Kolkata',
  'Pune',
  'Ahmedabad',
  'Jaipur',
  'Kochi',
  'Chandigarh',
  'Lucknow',
  'Indore',
  'Coimbatore',
  'Noida',
  'Gurugram',
  'Other City',
];
