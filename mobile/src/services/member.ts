/**
 * خدمات المتعلقة بالعضو والـ dashboard والمستندات.
 */
import { api } from './api';

export type MemberStatus = 'pending' | 'review' | 'approved' | 'rejected';

export type Member = {
  id: number;
  membership_number: string | null;
  full_name_ar: string;
  full_name_en: string;
  date_of_birth: string;
  age: number | null;
  address: string;
  occupation: string;
  phone: string;
  passport_number: string;
  emirates_id: string;
  status: MemberStatus;
  status_display: string;
  rejection_reason: string;
  submitted_at: string | null;
  reviewed_at: string | null;
  profile_completed: boolean;
  initial_payment_done: boolean;
  documents: MembershipDocument[];
  user: { id: number; email: string };
};

export type MembershipDocument = {
  id: number;
  doc_type: 'photo' | 'passport' | 'eid_front' | 'eid_back' | 'residency';
  doc_type_display: string;
  file_url: string;
  uploaded_at: string;
};

export type Invoice = {
  id: number;
  invoice_number: string;
  period_year: number;
  period_month: number | null;
  amount: string;
  currency: string;
  status: 'unpaid' | 'paid' | 'overdue' | 'cancelled';
  status_display: string;
  issued_at: string;
  due_date: string;
  paid_at: string | null;
  description: string;
  is_overdue: boolean;
};

export type MembershipCard = {
  id: number;
  serial: string;
  issued_at: string;
  expires_at: string;
  status: 'active' | 'expired' | 'revoked';
  status_display: string;
  front_image_url: string | null;
  back_image_url: string | null;
  pdf_url: string | null;
  qr_data: string;
  is_valid: boolean;
};

export type Subscription = {
  id: number;
  stripe_subscription_id: string;
  status: string;
  status_display: string;
  amount: string;
  currency: string;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  started_at: string;
  is_active: boolean;
  renews_in_days: number | null;
};

export type DashboardSummary = {
  member: Member;
  unpaid_invoices: Invoice[];
  next_due: string | null;
  total_due: number;
  active_card: MembershipCard | null;
  active_subscription: Subscription | null;
};

export const memberService = {
  async me(): Promise<Member> {
    const r = await api.get('/me/');
    return r.data;
  },

  async dashboard(): Promise<DashboardSummary> {
    const r = await api.get('/dashboard/');
    return r.data;
  },

  async uploadDocument(
    docType: MembershipDocument['doc_type'],
    fileUri: string,
    fileName: string,
    mimeType: string
  ): Promise<MembershipDocument> {
    const form = new FormData();
    form.append('doc_type', docType);
    // React Native FormData يقبل هذا الشكل
    form.append('file', {
      uri: fileUri,
      name: fileName,
      type: mimeType,
    } as any);
    const r = await api.post('/me/documents/', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return r.data;
  },

  async invoices(): Promise<Invoice[]> {
    const r = await api.get('/invoices/');
    return r.data.results ?? r.data;
  },

  async cards(): Promise<MembershipCard[]> {
    const r = await api.get('/cards/');
    return r.data.results ?? r.data;
  },

  async subscriptions(): Promise<Subscription[]> {
    const r = await api.get('/subscriptions/');
    return r.data.results ?? r.data;
  },

  async startStripeCheckoutForInvoice(
    invoiceId: number
  ): Promise<{ session_id: string; url: string }> {
    const r = await api.post(`/invoices/${invoiceId}/stripe_session/`);
    return r.data;
  },

  async requestCashForInvoice(invoiceId: number, notes?: string) {
    const r = await api.post(`/invoices/${invoiceId}/cash_request/`, {
      notes: notes || '',
    });
    return r.data;
  },

  async startSubscription(success_url?: string, cancel_url?: string) {
    const r = await api.post('/subscriptions/start/', {
      success_url,
      cancel_url,
    });
    return r.data as { url: string; session_id: string };
  },

  async billingPortal(return_url?: string) {
    const r = await api.post('/subscriptions/portal/', { return_url });
    return r.data as { url: string };
  },

  async cancelSubscription(id: number, atPeriodEnd = true) {
    const r = await api.post(`/subscriptions/${id}/cancel/`, {
      at_period_end: atPeriodEnd,
    });
    return r.data as Subscription;
  },
};
