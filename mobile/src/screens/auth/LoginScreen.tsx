import React, { useState } from 'react';
import { Alert, Image, StyleSheet, Text, View } from 'react-native';
import { Screen } from '@/components/Screen';
import { Input } from '@/components/Input';
import { Button } from '@/components/Button';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { useAuth } from '@/context/AuthContext';
import { t } from '@/utils/i18n';
import { LinearGradient } from 'expo-linear-gradient';

type Props = {
  navigation: any;
};

export const LoginScreen: React.FC<Props> = ({ navigation }) => {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<{ email?: string; password?: string }>(
    {}
  );

  const onSubmit = async () => {
    const errs: typeof errors = {};
    if (!email.trim()) errs.email = t('requiredField');
    else if (!/^\S+@\S+\.\S+$/.test(email)) errs.email = t('invalidEmail');
    if (!password) errs.password = t('requiredField');
    setErrors(errs);
    if (Object.keys(errs).length) return;

    setLoading(true);
    try {
      await login(email.trim().toLowerCase(), password);
    } catch (e: any) {
      const msg =
        e?.response?.status === 401
          ? t('invalidCredentials')
          : e?.message || t('networkError');
      Alert.alert(t('error'), msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen scroll>
      <LinearGradient
        colors={[colors.brand, colors.brandDark]}
        style={styles.hero}
      >
        <View style={styles.logoCircle}>
          <Text style={styles.logoText}>م</Text>
        </View>
        <Text style={styles.heroTitle}>{t('appName')}</Text>
        <Text style={styles.heroSubtitle}>{t('appSubtitle')}</Text>
      </LinearGradient>

      <View style={styles.form}>
        <Input
          label={t('email')}
          value={email}
          onChangeText={setEmail}
          autoCapitalize="none"
          keyboardType="email-address"
          leftIcon="mail-outline"
          error={errors.email}
        />
        <Input
          label={t('password')}
          value={password}
          onChangeText={setPassword}
          isPassword
          leftIcon="lock-closed-outline"
          error={errors.password}
        />

        <Button title={t('login')} onPress={onSubmit} loading={loading} />

        <View style={styles.divider}>
          <View style={styles.line} />
          <Text style={styles.dividerText}>—</Text>
          <View style={styles.line} />
        </View>

        <Button
          title={t('register')}
          variant="outline"
          onPress={() => navigation.navigate('Register')}
        />

        <Button
          title={t('forgotPassword')}
          variant="ghost"
          onPress={() =>
            Alert.alert(
              t('forgotPassword'),
              'تواصل مع الإدارة لإعادة تعيين كلمة السر.'
            )
          }
        />
      </View>
    </Screen>
  );
};

const styles = StyleSheet.create({
  hero: {
    paddingVertical: spacing.xxl,
    alignItems: 'center',
    borderRadius: 16,
    marginBottom: spacing.xl,
  },
  logoCircle: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.md,
  },
  logoText: {
    fontSize: 32,
    fontWeight: fontWeight.bold,
    color: colors.brand,
  },
  heroTitle: {
    fontSize: fontSize.xl,
    fontWeight: fontWeight.bold,
    color: '#fff',
  },
  heroSubtitle: {
    color: 'rgba(255,255,255,0.85)',
    fontSize: fontSize.sm,
    marginTop: spacing.xs,
  },
  form: { gap: spacing.sm },
  divider: {
    flexDirection: 'row',
    alignItems: 'center',
    marginVertical: spacing.md,
    gap: spacing.sm,
  },
  line: {
    flex: 1,
    height: 1,
    backgroundColor: colors.border,
  },
  dividerText: { color: colors.textMuted },
});
