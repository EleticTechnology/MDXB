/**
 * MDXB Membership — Root component.
 * يربط الـ AuthProvider بالـ RootNavigator ويحمّل الترجمة و RTL.
 */
import React, { useEffect, useState } from 'react';
import { I18nManager, StatusBar, View, ActivityIndicator } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { NavigationContainer } from '@react-navigation/native';
import * as Localization from 'expo-localization';

import { AuthProvider } from './src/context/AuthContext';
import { LocaleProvider } from './src/context/LocaleContext';
import RootNavigator from './src/navigation/RootNavigator';
import { setI18nLocale } from './src/utils/i18n';
import { colors } from './src/theme/colors';

export default function App() {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    (async () => {
      // قسم اللغة الأولية - عربي افتراضياً
      const deviceLocale = Localization.locale?.split('-')[0] || 'ar';
      const locale = ['ar', 'en'].includes(deviceLocale) ? deviceLocale : 'ar';
      setI18nLocale(locale as 'ar' | 'en');

      // فعّل RTL تلقائياً للعربية
      const shouldBeRTL = locale === 'ar';
      if (I18nManager.isRTL !== shouldBeRTL) {
        I18nManager.allowRTL(shouldBeRTL);
        I18nManager.forceRTL(shouldBeRTL);
        // ملاحظة: تغيير RTL في وقت التشغيل يتطلب إعادة تشغيل التطبيق
      }
      setReady(true);
    })();
  }, []);

  if (!ready) {
    return (
      <View
        style={{
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: colors.brand,
        }}
      >
        <ActivityIndicator size="large" color="#fff" />
      </View>
    );
  }

  return (
    <SafeAreaProvider>
      <StatusBar barStyle="light-content" backgroundColor={colors.brand} />
      <LocaleProvider>
        <AuthProvider>
          <NavigationContainer>
            <RootNavigator />
          </NavigationContainer>
        </AuthProvider>
      </LocaleProvider>
    </SafeAreaProvider>
  );
}
