import React from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { Screen } from '@/components/Screen';
import { useAuth } from '@/context/AuthContext';
import { useLocale } from '@/context/LocaleContext';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatDate } from '@/utils/format';

export const ProfileScreen: React.FC = () => {
  const { member, logout } = useAuth();
  const { locale, setLocale } = useLocale();

  if (!member) return null;

  const onLogout = () => {
    Alert.alert(t('logout'), 'هل تريد تسجيل الخروج؟', [
      { text: t('cancel'), style: 'cancel' },
      { text: t('logout'), style: 'destructive', onPress: logout },
    ]);
  };

  const Row = ({
    icon,
    label,
    value,
  }: {
    icon: React.ComponentProps<typeof Ionicons>['name'];
    label: string;
    value: string;
  }) => (
    <View style={styles.row}>
      <Ionicons name={icon} size={18} color={colors.textSecondary} />
      <View style={{ flex: 1 }}>
        <Text style={styles.rowLabel}>{label}</Text>
        <Text style={styles.rowValue}>{value}</Text>
      </View>
    </View>
  );

  return (
    <>
      <Header title={t('profile')} />
      <Screen scroll>
        <Card style={{ alignItems: 'center', paddingVertical: spacing.xl }}>
          <View style={styles.avatar}>
            <Text style={styles.avatarText}>
              {member.full_name_ar?.charAt(0) || '?'}
            </Text>
          </View>
          <Text style={styles.name}>{member.full_name_ar}</Text>
          {member.full_name_en ? (
            <Text style={styles.nameEn}>{member.full_name_en}</Text>
          ) : null}
          {member.membership_number ? (
            <Text style={styles.memNum}>#{member.membership_number}</Text>
          ) : null}
        </Card>

        <Card style={{ marginTop: spacing.lg, gap: spacing.md }}>
          <Row icon="mail-outline" label={t('email')} value={member.user.email} />
          <Row icon="call-outline" label={t('phone')} value={member.phone} />
          <Row
            icon="calendar-outline"
            label={t('dateOfBirth')}
            value={formatDate(member.date_of_birth)}
          />
          <Row
            icon="briefcase-outline"
            label={t('occupation')}
            value={member.occupation}
          />
          <Row
            icon="home-outline"
            label={t('address')}
            value={member.address}
          />
          <Row
            icon="airplane-outline"
            label={t('passportNumber')}
            value={member.passport_number}
          />
          <Row
            icon="card-outline"
            label={t('emiratesId')}
            value={member.emirates_id}
          />
        </Card>

        <Card style={{ marginTop: spacing.lg }}>
          <Text style={styles.sectionTitle}>{t('changeLanguage')}</Text>
          <View style={styles.langRow}>
            <Button
              title={t('arabic')}
              variant={locale === 'ar' ? 'primary' : 'outline'}
              onPress={() => setLocale('ar')}
              fullWidth={false}
              style={{ flex: 1 }}
            />
            <Button
              title={t('english')}
              variant={locale === 'en' ? 'primary' : 'outline'}
              onPress={() => setLocale('en')}
              fullWidth={false}
              style={{ flex: 1 }}
            />
          </View>
        </Card>

        <Button
          title={t('logout')}
          variant="danger"
          onPress={onLogout}
          style={{ marginTop: spacing.xl }}
        />
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  avatar: {
    width: 96,
    height: 96,
    borderRadius: 48,
    backgroundColor: colors.brand,
    alignItems: 'center',
    justifyContent: 'center',
  },
  avatarText: {
    color: '#fff',
    fontSize: 40,
    fontWeight: fontWeight.bold,
  },
  name: {
    fontSize: fontSize.xl,
    fontWeight: fontWeight.bold,
    color: colors.textPrimary,
    marginTop: spacing.md,
  },
  nameEn: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginTop: spacing.xs,
  },
  memNum: {
    fontSize: fontSize.sm,
    color: colors.brand,
    fontWeight: fontWeight.semibold,
    marginTop: spacing.xs,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingVertical: spacing.xs,
  },
  rowLabel: { fontSize: fontSize.xs, color: colors.textMuted },
  rowValue: {
    fontSize: fontSize.sm,
    color: colors.textPrimary,
    marginTop: 2,
  },
  sectionTitle: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
    color: colors.textPrimary,
    marginBottom: spacing.md,
  },
  langRow: { flexDirection: 'row', gap: spacing.md },
});
