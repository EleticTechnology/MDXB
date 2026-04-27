/**
 * عميل HTTP موحّد مع تجديد توكن JWT تلقائياً.
 * يقرأ apiUrl من app.json -> expo.extra.apiUrl
 */
import axios, {
  AxiosError,
  AxiosInstance,
  AxiosRequestConfig,
  InternalAxiosRequestConfig,
} from 'axios';
import Constants from 'expo-constants';
import { tokenStore } from './tokenStore';

const API_URL =
  (Constants.expoConfig?.extra?.apiUrl as string) ||
  'https://membership.almerrikh-uae.com/api/v1';

export const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: 20000,
  headers: { Accept: 'application/json' },
});

// ====== Request interceptor: ضع التوكن ======
api.interceptors.request.use(
  async (config: InternalAxiosRequestConfig) => {
    const token = await tokenStore.getAccess();
    if (token) {
      config.headers = config.headers ?? {};
      (config.headers as any).Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (err) => Promise.reject(err)
);

// ====== Response interceptor: refresh عند 401 ======
let refreshing: Promise<string | null> | null = null;

async function performRefresh(): Promise<string | null> {
  const refresh = await tokenStore.getRefresh();
  if (!refresh) return null;
  try {
    const res = await axios.post(`${API_URL}/auth/refresh/`, { refresh });
    const newAccess = res.data?.access;
    if (newAccess) {
      await tokenStore.saveAccess(newAccess);
      return newAccess;
    }
  } catch {
    /* ignore */
  }
  await tokenStore.clear();
  return null;
}

api.interceptors.response.use(
  (r) => r,
  async (error: AxiosError) => {
    const original = error.config as AxiosRequestConfig & { _retry?: boolean };
    const status = error.response?.status;

    if (status === 401 && original && !original._retry) {
      original._retry = true;
      if (!refreshing) {
        refreshing = performRefresh().finally(() => {
          refreshing = null;
        });
      }
      const newToken = await refreshing;
      if (newToken) {
        original.headers = original.headers ?? {};
        (original.headers as any).Authorization = `Bearer ${newToken}`;
        return api.request(original);
      }
    }
    return Promise.reject(error);
  }
);

export { API_URL };
