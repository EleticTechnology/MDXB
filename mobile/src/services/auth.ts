/**
 * خدمات المصادقة: تسجيل دخول، تسجيل عضوية، خروج.
 */
import { api } from './api';
import { tokenStore } from './tokenStore';

export type RegisterPayload = {
  email: string;
  password: string;
  full_name_ar: string;
  full_name_en?: string;
  date_of_birth: string; // YYYY-MM-DD
  address: string;
  occupation: string;
  phone: string;
  passport_number: string;
  emirates_id: string;
};

export const authService = {
  async login(email: string, password: string) {
    const res = await api.post('/auth/token/', { email, password });
    const { access, refresh } = res.data;
    await tokenStore.saveBoth(access, refresh);
    return res.data;
  },

  async register(payload: RegisterPayload) {
    const res = await api.post('/register/', payload);
    return res.data;
  },

  async verifyToken(): Promise<boolean> {
    const access = await tokenStore.getAccess();
    if (!access) return false;
    try {
      await api.post('/auth/verify/', { token: access });
      return true;
    } catch {
      return false;
    }
  },

  async logout() {
    await tokenStore.clear();
  },
};
