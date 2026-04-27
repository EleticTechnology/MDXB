import React, { useCallback, useEffect, useState } from 'react';
import {
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { StatusBadge } from '@/components/StatusBadge';
import { EmptyState } from '@/components/EmptyState';
import { Loading } from '@/components/Loading';
import { memberService, Invoice } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatCurrency, formatDate } from '@/utils/format';

const VARIANT: Record<Invoice['status'], 'success' | 'warning' | 'danger' | 'neutral'> = {
  paid: 'success',
  unpaid: 'warning',
  overdue: 'danger',
  cancelled: 'neutral',
};

type Props = { navigation: any };

export const InvoicesScreen: React.FC<Props> = ({ navigation }) => {
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const d = await memberService.invoices();
      setInvoices(d);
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

  if (loading) return <Loading />;

  return (
    <>
      <Header title={t('invoices')} />
      <FlatList
        data={invoices}
        keyExtractor={(i) => String(i.id)}
        contentContainerStyle={{ padding: spacing.lg, gap: spacing.md, flexGrow: 1 }}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              load();
            }}
          />
        }
        ListEmptyComponent={
          <EmptyState
            icon="receipt-outline"
            title="لا توجد فواتير"
            subtitle={t('noUnpaid')}
          />
        }
        renderItem={({ item }) => (
          <Pressable
            onPress={() =>
              navigation.navigate('InvoiceDetail', { invoiceId: item.id })
            }
          >
            <Card>
              <View style={styles.rowTop}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.invoiceNum}>#{item.invoice_number}</Text>
                  <Text style={styles.desc} numberOfLines={1}>
                    {item.description}
                  </Text>
                </View>
                <StatusBadge
                  label={item.status_display}
                  variant={
                    item.is_overdue && item.status === 'unpaid'
                      ? 'danger'
                      : VARIANT[item.status]
                  }
                />
              </View>
              <View style={styles.rowBottom}>
                <View>
                  <Text style={styles.lineLabel}>{t('amount')}</Text>
                  <Text style={styles.amount}>
                    {formatCurrency(item.amount, item.currency)}
                  </Text>
                </View>
                <View style={{ alignItems: 'flex-end' }}>
                  <Text style={styles.lineLabel}>{t('dueDate')}</Text>
                  <Text style={styles.due}>{formatDate(item.due_date)}</Text>
                </View>
              </View>
            </Card>
          </Pressable>
        )}
      />
    </>
  );
};

const styles = StyleSheet.create({
  rowTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.md,
  },
  invoiceNum: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.bold,
    color: colors.textPrimary,
  },
  desc: {
    fontSize: fontSize.xs,
    color: colors.textSecondary,
    marginTop: 2,
  },
  rowBottom: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginTop: spacing.md,
    paddingTop: spacing.md,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  lineLabel: { fontSize: fontSize.xs, color: colors.textMuted },
  amount: {
    fontSize: fontSize.lg,
    fontWeight: fontWeight.bold,
    color: colors.brand,
    marginTop: 2,
  },
  due: {
    fontSize: fontSize.sm,
    color: colors.textPrimary,
    marginTop: 2,
  },
});
