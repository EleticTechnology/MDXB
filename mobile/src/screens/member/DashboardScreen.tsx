import React, { useCallback, useEffect, useState } from 'react';
import {
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { LinearGradient } from 'expo-linear-gradient';
import { Screen } from '@/components/Screen';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { StatusBadge } from '@/components/StatusBadge';
import { Loading } from '@/components/Loading';
import { memberService, DashboardSummary } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatCurrency, formatDate } from '@/utils/format';

type Props = { navigation: any };

export const DashboardScreen: React.FC<Props> = ({ navigation }) => {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const d = await memberService.dashboard();
      setData(d);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
    const unsub = navigation.addListener('focus', load);
    return unsub;
  }, [load, navigation]);

  const onRefresh = async () => {
    setRefreshing(true);
    await load();
  };

  if (loading) return <Loading />;
  if (!data) return null;

  const { member, unpaid_invoices, total_due, next_due, active_card, active_subscription } = data;

  return (
    <Screen
      scroll
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} />
      }
    >
      <LinearGradient
        colors={[colors.brand, colors.brandDark]}
        style={styles.hero}
      >
        <Text style={styles.welcome}>{t('welcome')}</Text>
        <Text style={styles.name}>{member.full_name_ar}</Text>
        {member.membership_number ? (
          <Text style={styles.membershipNum}>
            {t('membershipNumber')}: {member.membership_number}
          </Text>
        ) : null}
      </LinearGradient>

      {/* بطاقة العضوية */}
      <Card style={{ marginTop: spacing.lg }}>
        <View style={styles.cardHead}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
            <Ionicons name="card" size={22} color={colors.brand} />
            <Text style={styles.cardTitle}>{t('activeCard')}</Text>
          </View>
          {active_card ? (
            <StatusBadge
              label={active_card.is_valid ? t('paid') : 'منتهية'}
              variant={active_card.is_valid ? 'success' : 'danger'}
            />
          ) : null}
        </View>
        {active_card ? (
          <>
            <Text style={styles.cardLine}>
              {t('cardExpires')}: {formatDate(active_card.expires_at)}
            </Text>
            <Button
              title={t('card')}
              variant="outline"
              onPress={() => navigation.navigate('Card')}
              style={{ marginTop: spacing.md }}
            />
          </>
        ) : (
          <Text style={styles.muted}>{t('noActiveCard')}</Text>
        )}
      </Card>

      {/* الفواتير المستحقة */}
      <Card style={{ marginTop: spacing.lg }}>
        <View style={styles.cardHead}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
            <Ionicons name="cash-outline" size={22} color={colors.brand} />
            <Text style={styles.cardTitle}>{t('totalDue')}</Text>
          </View>
        </View>
        {unpaid_invoices.length > 0 ? (
          <>
            <Text style={styles.bigAmount}>{formatCurrency(total_due)}</Text>
            {next_due ? (
              <Text style={styles.cardLine}>
                {t('nextDue')}: {formatDate(next_due)}
              </Text>
            ) : null}
            <Button
              title={`${t('payNow')} (${unpaid_invoices.length})`}
              onPress={() => navigation.navigate('InvoicesTab')}
              style={{ marginTop: spacing.md }}
            />
          </>
        ) : (
          <Text style={styles.muted}>{t('noUnpaid')}</Text>
        )}
      </Card>

      {/* الاشتراك */}
      <Card style={{ marginTop: spacing.lg }}>
        <View style={styles.cardHead}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
            <Ionicons name="repeat" size={22} color={colors.brand} />
            <Text style={styles.cardTitle}>الاشتراك التلقائي</Text>
          </View>
          {active_subscription ? (
            <StatusBadge label={t('paid')} variant="success" />
          ) : null}
        </View>
        {active_subscription ? (
          <>
            <Text style={styles.cardLine}>
              {formatCurrency(active_subscription.amount, active_subscription.currency)} / شهرياً
            </Text>
            <Text style={styles.cardLine}>
              يجدد في: {formatDate(active_subscription.current_period_end)}
            </Text>
            <Button
              title={t('manageSubscription')}
              variant="outline"
              onPress={() => navigation.navigate('Subscription')}
              style={{ marginTop: spacing.md }}
            />
          </>
        ) : (
          <>
            <Text style={styles.muted}>
              فعّل الدفع التلقائي شهرياً عبر بطاقتك.
            </Text>
            <Button
              title={t('startSubscription')}
              onPress={() => navigation.navigate('Subscription')}
              style={{ marginTop: spacing.md }}
            />
          </>
        )}
      </Card>
    </Screen>
  );
};

const styles = StyleSheet.create({
  hero: {
    padding: spacing.xl,
    borderRadius: radius.lg,
    alignItems: 'flex-start',
  },
  welcome: { color: 'rgba(255,255,255,0.85)', fontSize: fontSize.sm },
  name: {
    color: '#fff',
    fontSize: fontSize.xxl,
    fontWeight: fontWeight.bold,
    marginTop: spacing.xs,
  },
  membershipNum: {
    color: 'rgba(255,255,255,0.9)',
    marginTop: spacing.sm,
    fontSize: fontSize.sm,
  },
  cardHead: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: spacing.sm,
  },
  cardTitle: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
    color: colors.textPrimary,
  },
  cardLine: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginTop: spacing.xs,
  },
  bigAmount: {
    fontSize: fontSize.display,
    fontWeight: fontWeight.bold,
    color: colors.danger,
    marginTop: spacing.sm,
  },
  muted: {
    fontSize: fontSize.sm,
    color: colors.textMuted,
    marginTop: spacing.sm,
  },
});
