/**
 * تخزين توكن JWT في SecureStore (مشفر على iOS Keychain / Android Keystore).
 */
import * as SecureStore from 'expo-secure-store';

const ACCESS_KEY = 'mdxb_access_token';
const REFRESH_KEY = 'mdxb_refresh_token';

export const tokenStore = {
  async saveAccess(token: string) {
    await SecureStore.setItemAsync(ACCESS_KEY, token);
  },
  async saveRefresh(token: string) {
    await SecureStore.setItemAsync(REFRESH_KEY, token);
  },
  async saveBoth(access: string, refresh: string) {
    await Promise.all([
      SecureStore.setItemAsync(ACCESS_KEY, access),
      SecureStore.setItemAsync(REFRESH_KEY, refresh),
    ]);
  },
  async getAccess(): Promise<string | null> {
    return SecureStore.getItemAsync(ACCESS_KEY);
  },
  async getRefresh(): Promise<string | null> {
    return SecureStore.getItemAsync(REFRESH_KEY);
  },
  async clear() {
    await Promise.all([
      SecureStore.deleteItemAsync(ACCESS_KEY).catch(() => {}),
      SecureStore.deleteItemAsync(REFRESH_KEY).catch(() => {}),
    ]);
  },
};
