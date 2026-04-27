import React from 'react';
import { Pressable, RefreshControl, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Screen } from '@/components/Screen';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { StatusBadge } from '@/components/StatusBadge';
import { useAuth } from '@/context/AuthContext';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatDate } from '@/utils/format';

const STATUS_VARIANT: Record<string, 'warning' | 'info' | 'success' | 'danger'> = {
  pending: 'warning',
  review: 'info',
  approved: 'success',
  rejected: 'danger',
};

export const ApplicationStatusScreen: React.FC = () => {
  const { member, refresh, logout } = useAuth();
  const [refreshing, setRefreshing] = React.useState(false);

  const onRefresh = async () => {
    setRefreshing(true);
    await refresh();
    setRefreshing(false);
  };

  if (!member) return null;

  const statusVariant = STATUS_VARIANT[member.status] ?? 'neutral';

  return (
    <>
      <Header
        title="حالة الطلب"
        right={
          <Pressable onPress={logout} hitSlop={10}>
            <Ionicons name="log-out-outline" size={22} color={colors.brand} />
          </Pressable>
        }
      />
      <Screen
        scroll
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
        }
      >
        <Card style={{ alignItems: 'center', paddingVertical: spacing.xxl }}>
          <Ionicons
            name={
              member.status === 'approved'
                ? 'checkmark-circle'
                : member.status === 'rejected'
                ? 'close-circle'
                : 'time-outline'
            }
            size={72}
            color={
              member.status === 'approved'
                ? colors.success
                : member.status === 'rejected'
                ? colors.danger
                : colors.warning
            }
          />
          <Text style={styles.greet}>أهلاً {member.full_name_ar}</Text>
          <View style={{ marginTop: spacing.md }}>
            <StatusBadge label={member.status_display} variant={statusVariant} />
          </View>
          <Text style={styles.msg}>
            {member.status === 'review' &&
              'طلبك قيد المراجعة. سيتم إعلامك بالنتيجة قريباً عبر البريد.'}
            {member.status === 'pending' &&
              'يرجى استكمال رفع المستندات لإرسال طلبك للمراجعة.'}
            {member.status === 'rejected' &&
              member.rejection_reason &&
              `سبب الرفض: ${member.rejection_reason}`}
            {member.status === 'approved' &&
              'تمت الموافقة على عضويتك! انتقل للوحة التحكم.'}
          </Text>
          {member.submitted_at ? (
            <Text style={styles.time}>
              تم الإرسال: {formatDate(member.submitted_at)}
            </Text>
          ) : null}
        </Card>

        <Button
          title={t('refresh')}
          variant="outline"
          onPress={onRefresh}
          style={{ marginTop: spacing.lg }}
        />
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  greet: {
    fontSize: fontSize.xl,
    fontWeight: fontWeight.bold,
    color: colors.textPrimary,
    marginTop: spacing.md,
    textAlign: 'center',
  },
  msg: {
    fontSize: fontSize.md,
    color: colors.textSecondary,
    textAlign: 'center',
    marginTop: spacing.lg,
    paddingHorizontal: spacing.md,
    lineHeight: 22,
  },
  time: {
    marginTop: spacing.lg,
    fontSize: fontSize.xs,
    color: colors.textMuted,
  },
});
