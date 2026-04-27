/**
 * Context للمصادقة - يتحكم بحالة المستخدم على مستوى التطبيق.
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { authService, RegisterPayload } from '@/services/auth';
import { memberService, Member } from '@/services/member';
import { tokenStore } from '@/services/tokenStore';

type AuthState = {
  loading: boolean;
  isAuthenticated: boolean;
  member: Member | null;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<{ member_id: number }>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
};

const AuthContext = createContext<AuthState | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [loading, setLoading] = useState(true);
  const [member, setMember] = useState<Member | null>(null);
  const [hasToken, setHasToken] = useState(false);

  const loadProfile = useCallback(async () => {
    try {
      const m = await memberService.me();
      setMember(m);
      setHasToken(true);
    } catch (e: any) {
      if (e?.response?.status === 404) {
        setMember(null);
        setHasToken(true);
      } else {
        await tokenStore.clear();
        setMember(null);
        setHasToken(false);
        throw e;
      }
    }
  }, []);

  useEffect(() => {
    (async () => {
      const access = await tokenStore.getAccess();
      if (access) {
        try {
          await loadProfile();
        } catch {
          /* token invalid */
        }
      }
      setLoading(false);
    })();
  }, [loadProfile]);

  const login = useCallback(
    async (email: string, password: string) => {
      await authService.login(email, password);
      await loadProfile();
    },
    [loadProfile]
  );

  const register = useCallback(
    async (payload: RegisterPayload) => {
      const r = await authService.register(payload);
      await loadProfile().catch(() => {});
      return r;
    },
    [loadProfile]
  );

  const logout = useCallback(async () => {
    await authService.logout();
    setMember(null);
    setHasToken(false);
  }, []);

  const refresh = useCallback(async () => {
    try {
      await loadProfile();
    } catch {
      /* ignore */
    }
  }, [loadProfile]);

  const value = useMemo<AuthState>(
    () => ({
      loading,
      isAuthenticated: hasToken,
      member,
      login,
      register,
      logout,
      refresh,
    }),
    [loading, hasToken, member, login, register, logout, refresh]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
