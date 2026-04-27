/**
 * Context للغة - يسمح بتبديل ar/en في وقت التشغيل.
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from 'react';
import { I18nManager } from 'react-native';
import * as Updates from 'expo-updates';
import { i18n, Locale, setI18nLocale } from '@/utils/i18n';

type LocaleState = {
  locale: Locale;
  isRTL: boolean;
  setLocale: (l: Locale) => Promise<void>;
};

const LocaleContext = createContext<LocaleState | undefined>(undefined);

export const LocaleProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [locale, setLocaleState] = useState<Locale>(
    (i18n.locale as Locale) || 'ar'
  );

  const setLocale = useCallback(async (l: Locale) => {
    setI18nLocale(l);
    setLocaleState(l);

    const shouldBeRTL = l === 'ar';
    if (I18nManager.isRTL !== shouldBeRTL) {
      I18nManager.allowRTL(shouldBeRTL);
      I18nManager.forceRTL(shouldBeRTL);
      // تغيير RTL يتطلب إعادة تحميل التطبيق
      try {
        await Updates.reloadAsync();
      } catch {
        // أثناء التطوير عبر Expo Go قد تفشل reloadAsync، تجاهل
      }
    }
  }, []);

  const value = useMemo<LocaleState>(
    () => ({ locale, isRTL: I18nManager.isRTL, setLocale }),
    [locale, setLocale]
  );

  return (
    <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>
  );
};

export function useLocale(): LocaleState {
  const ctx = useContext(LocaleContext);
  if (!ctx) throw new Error('useLocale must be used inside LocaleProvider');
  return ctx;
}
