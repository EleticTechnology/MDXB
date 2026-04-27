import React, { useState } from 'react';
import { Alert, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import DateTimePicker, { DateTimePickerEvent } from '@react-native-community/datetimepicker';
import { Screen } from '@/components/Screen';
import { Header } from '@/components/Header';
import { Input } from '@/components/Input';
import { Button } from '@/components/Button';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';
import { useAuth } from '@/context/AuthContext';
import { t } from '@/utils/i18n';
import { formatDate } from '@/utils/format';

type Props = { navigation: any };

export const RegisterScreen: React.FC<Props> = ({ navigation }) => {
  const { register } = useAuth();
  const [loading, setLoading] = useState(false);
  const [showDate, setShowDate] = useState(false);
  const [form, setForm] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    full_name_ar: '',
    full_name_en: '',
    date_of_birth: '',
    address: '',
    occupation: '',
    phone: '',
    passport_number: '',
    emirates_id: '',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const set = (k: keyof typeof form) => (v: string) =>
    setForm((s) => ({ ...s, [k]: v }));

  const onDateChange = (e: DateTimePickerEvent, d?: Date) => {
    if (Platform.OS !== 'ios') setShowDate(false);
    if (d) {
      const iso = d.toISOString().split('T')[0];
      setForm((s) => ({ ...s, date_of_birth: iso }));
    }
  };

  const validate = (): boolean => {
    const errs: Record<string, string> = {};
    if (!form.email) errs.email = t('requiredField');
    else if (!/^\S+@\S+\.\S+$/.test(form.email)) errs.email = t('invalidEmail');
    if (!form.password) errs.password = t('requiredField');
    else if (form.password.length < 8) errs.password = t('passwordTooShort');
    if (form.password !== form.confirmPassword)
      errs.confirmPassword = t('passwordsDontMatch');
    [
      'full_name_ar',
      'date_of_birth',
      'address',
      'occupation',
      'phone',
      'passport_number',
      'emirates_id',
    ].forEach((k) => {
      if (!(form as any)[k]) errs[k] = t('requiredField');
    });
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const onSubmit = async () => {
    if (!validate()) return;
    setLoading(true);
    try {
      await register({
        email: form.email.trim().toLowerCase(),
        password: form.password,
        full_name_ar: form.full_name_ar.trim(),
        full_name_en: form.full_name_en.trim(),
        date_of_birth: form.date_of_birth,
        address: form.address.trim(),
        occupation: form.occupation.trim(),
        phone: form.phone.trim(),
        passport_number: form.passport_number.trim(),
        emirates_id: form.emirates_id.trim(),
      });
      Alert.alert(t('success'), t('registerSuccess'));
      // التنقل سيحدث تلقائياً بعد تحميل الـ profile (RootNavigator يقرر بناءً على status)
    } catch (e: any) {
      const data = e?.response?.data;
      if (data && typeof data === 'object') {
        const newErr: Record<string, string> = {};
        Object.keys(data).forEach((k) => {
          newErr[k] = Array.isArray(data[k]) ? data[k][0] : String(data[k]);
        });
        setErrors(newErr);
      } else {
        Alert.alert(t('error'), e?.message || t('networkError'));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Header title={t('register')} showBack />
      <Screen scroll>
        <Text style={styles.section}>الحساب</Text>
        <Input
          label={t('email')}
          value={form.email}
          onChangeText={set('email')}
          keyboardType="email-address"
          autoCapitalize="none"
          leftIcon="mail-outline"
          error={errors.email}
        />
        <Input
          label={t('password')}
          value={form.password}
          onChangeText={set('password')}
          isPassword
          leftIcon="lock-closed-outline"
          error={errors.password}
        />
        <Input
          label={t('confirmPassword')}
          value={form.confirmPassword}
          onChangeText={set('confirmPassword')}
          isPassword
          leftIcon="lock-closed-outline"
          error={errors.confirmPassword}
        />

        <Text style={styles.section}>المعلومات الشخصية</Text>
        <Input
          label={t('fullNameAr')}
          value={form.full_name_ar}
          onChangeText={set('full_name_ar')}
          leftIcon="person-outline"
          error={errors.full_name_ar}
        />
        <Input
          label={t('fullNameEn')}
          value={form.full_name_en}
          onChangeText={set('full_name_en')}
          leftIcon="person-outline"
          autoCapitalize="words"
          error={errors.full_name_en}
        />

        <Text style={styles.label}>{t('dateOfBirth')}</Text>
        <Pressable
          onPress={() => setShowDate(true)}
          style={[
            styles.datePick,
            { borderColor: errors.date_of_birth ? colors.danger : colors.border },
          ]}
        >
          <Text
            style={{
              color: form.date_of_birth ? colors.textPrimary : colors.textMuted,
            }}
          >
            {form.date_of_birth ? formatDate(form.date_of_birth) : 'YYYY-MM-DD'}
          </Text>
        </Pressable>
        {errors.date_of_birth ? (
          <Text style={styles.err}>{errors.date_of_birth}</Text>
        ) : null}
        {showDate ? (
          <DateTimePicker
            value={form.date_of_birth ? new Date(form.date_of_birth) : new Date(1990, 0, 1)}
            mode="date"
            maximumDate={new Date()}
            onChange={onDateChange}
          />
        ) : null}

        <Input
          label={t('address')}
          value={form.address}
          onChangeText={set('address')}
          multiline
          leftIcon="home-outline"
          error={errors.address}
        />
        <Input
          label={t('occupation')}
          value={form.occupation}
          onChangeText={set('occupation')}
          leftIcon="briefcase-outline"
          error={errors.occupation}
        />
        <Input
          label={t('phone')}
          value={form.phone}
          onChangeText={set('phone')}
          keyboardType="phone-pad"
          leftIcon="call-outline"
          error={errors.phone}
        />
        <Input
          label={t('passportNumber')}
          value={form.passport_number}
          onChangeText={set('passport_number')}
          autoCapitalize="characters"
          leftIcon="airplane-outline"
          error={errors.passport_number}
        />
        <Input
          label={t('emiratesId')}
          value={form.emirates_id}
          onChangeText={set('emirates_id')}
          keyboardType="number-pad"
          leftIcon="card-outline"
          error={errors.emirates_id}
        />

        <Button
          title={t('submit')}
          onPress={onSubmit}
          loading={loading}
          style={{ marginTop: spacing.lg }}
        />
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  section: {
    fontSize: fontSize.lg,
    fontWeight: fontWeight.bold,
    color: colors.brand,
    marginTop: spacing.md,
    marginBottom: spacing.sm,
  },
  label: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginBottom: spacing.xs,
    fontWeight: fontWeight.medium,
  },
  datePick: {
    minHeight: 48,
    borderWidth: 1,
    borderRadius: radius.md,
    paddingHorizontal: spacing.md,
    justifyContent: 'center',
    backgroundColor: colors.card,
    marginBottom: spacing.sm,
  },
  err: {
    fontSize: fontSize.xs,
    color: colors.danger,
    marginBottom: spacing.sm,
  },
});
