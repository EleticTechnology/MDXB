import React, { useCallback, useEffect, useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as WebBrowser from 'expo-web-browser';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { StatusBadge } from '@/components/StatusBadge';
import { Loading } from '@/components/Loading';
import { Screen } from '@/components/Screen';
import { memberService, Subscription } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatCurrency, formatDate } from '@/utils/format';

export const SubscriptionScreen: React.FC = () => {
  const [subs, setSubs] = useState<Subscription[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const r = await memberService.subscriptions();
      setSubs(r);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const start = async () => {
    setBusy(true);
    try {
      const r = await memberService.startSubscription();
      await WebBrowser.openBrowserAsync(r.url);
      await load();
    } catch (e: any) {
      Alert.alert(
        t('error'),
        e?.response?.data?.detail || e?.message || t('networkError')
      );
    } finally {
      setBusy(false);
    }
  };

  const portal = async () => {
    setBusy(true);
    try {
      const r = await memberService.billingPortal();
      await WebBrowser.openBrowserAsync(r.url);
    } catch (e: any) {
      Alert.alert(
        t('error'),
        e?.response?.data?.detail || e?.message || t('networkError')
      );
    } finally {
      setBusy(false);
    }
  };

  const cancel = (sub: Subscription) => {
    Alert.alert(
      t('cancelSubscription'),
      'هل أنت متأكد من إلغاء الاشتراك في نهاية الفترة الحالية؟',
      [
        { text: t('cancel'), style: 'cancel' },
        {
          text: 'تأكيد الإلغاء',
          style: 'destructive',
          onPress: async () => {
            setBusy(true);
            try {
              await memberService.cancelSubscription(sub.id, true);
              await load();
            } catch (e: any) {
              Alert.alert(
                t('error'),
                e?.response?.data?.detail || e?.message
              );
            } finally {
              setBusy(false);
            }
          },
        },
      ]
    );
  };

  if (loading) return <Loading />;

  const active = subs.find((s) => s.is_active);

  return (
    <>
      <Header title="الاشتراك التلقائي" showBack />
      <Screen scroll>
        {active ? (
          <Card>
            <View style={styles.head}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
                <Ionicons name="repeat" size={22} color={colors.brand} />
                <Text style={styles.title}>{t('activeSubscription')}</Text>
              </View>
              <StatusBadge label={active.status_display} variant="success" />
            </View>
            <Text style={styles.amount}>
              {formatCurrency(active.amount, active.currency)} / شهرياً
            </Text>
            <Text style={styles.line}>
              فترة الاشتراك: {formatDate(active.current_period_start)} —{' '}
              {formatDate(active.current_period_end)}
            </Text>
            {active.cancel_at_period_end ? (
              <Text style={[styles.line, { color: colors.warning }]}>
                ⚠ سيُلغى الاشتراك في نهاية الفترة الحالية
              </Text>
            ) : null}
            <Button
              title={t('manageSubscription')}
              variant="outline"
              onPress={portal}
              loading={busy}
              style={{ marginTop: spacing.lg }}
            />
            {!active.cancel_at_period_end ? (
              <Button
                title={t('cancelSubscription')}
                variant="danger"
                onPress={() => cancel(active)}
                style={{ marginTop: spacing.sm }}
              />
            ) : null}
          </Card>
        ) : (
          <Card>
            <Ionicons
              name="card-outline"
              size={48}
              color={colors.brand}
              style={{ alignSelf: 'center' }}
            />
            <Text style={styles.title}>فعّل الاشتراك التلقائي</Text>
            <Text style={styles.line}>
              لتسديد الرسوم الشهرية تلقائياً عبر بطاقتك. يمكن الإلغاء في أي وقت.
            </Text>
            <Button
              title={t('startSubscription')}
              onPress={start}
              loading={busy}
              style={{ marginTop: spacing.lg }}
            />
          </Card>
        )}
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  head: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  title: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
    color: colors.textPrimary,
    marginTop: spacing.sm,
    textAlign: 'center',
  },
  amount: {
    fontSize: fontSize.xxl,
    fontWeight: fontWeight.bold,
    color: colors.brand,
    marginTop: spacing.lg,
    textAlign: 'center',
  },
  line: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginTop: spacing.sm,
    textAlign: 'center',
    lineHeight: 22,
  },
});
