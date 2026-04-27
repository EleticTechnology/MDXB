/**
 * ألوان رابطة المريخ بدبي - الأحمر السوداني الرسمي.
 */
export const colors = {
  brand: '#c8102e',          // أحمر المريخ الرسمي
  brandDark: '#8a0a1f',
  brandLight: '#ef4868',
  accent: '#FFD700',         // ذهبي
  bg: '#f7f7fa',
  card: '#ffffff',
  border: '#e5e7eb',
  textPrimary: '#0f172a',
  textSecondary: '#475569',
  textMuted: '#94a3b8',
  success: '#16a34a',
  warning: '#f59e0b',
  danger: '#dc2626',
  info: '#0284c7',
  overlay: 'rgba(0,0,0,0.5)',

  // Status colors for membership
  statusPending: '#f59e0b',
  statusApproved: '#16a34a',
  statusRejected: '#dc2626',
  statusReview: '#0284c7',
} as const;

export type ColorName = keyof typeof colors;
