import React, { useEffect, useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import * as WebBrowser from 'expo-web-browser';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { StatusBadge } from '@/components/StatusBadge';
import { Loading } from '@/components/Loading';
import { Screen } from '@/components/Screen';
import { Input } from '@/components/Input';
import { memberService, Invoice } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatCurrency, formatDate } from '@/utils/format';

type Props = { route: any; navigation: any };

export const InvoiceDetailScreen: React.FC<Props> = ({ route, navigation }) => {
  const invoiceId: number = route.params.invoiceId;
  const [invoice, setInvoice] = useState<Invoice | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<'stripe' | 'cash' | null>(null);
  const [cashNote, setCashNote] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const all = await memberService.invoices();
        setInvoice(all.find((i) => i.id === invoiceId) || null);
      } finally {
        setLoading(false);
      }
    })();
  }, [invoiceId]);

  if (loading) return <Loading />;
  if (!invoice) return null;

  const payStripe = async () => {
    setBusy('stripe');
    try {
      const res = await memberService.startStripeCheckoutForInvoice(invoice.id);
      await WebBrowser.openBrowserAsync(res.url);
      // بعد رجوع المستخدم، حدّث الفاتورة
      const all = await memberService.invoices();
      setInvoice(all.find((i) => i.id === invoice.id) || invoice);
    } catch (e: any) {
      Alert.alert(
        t('error'),
        e?.response?.data?.detail || e?.message || t('networkError')
      );
    } finally {
      setBusy(null);
    }
  };

  const payCash = async () => {
    setBusy('cash');
    try {
      await memberService.requestCashForInvoice(invoice.id, cashNote);
      Alert.alert(t('success'), t('cashRequestSent'));
      navigation.goBack();
    } catch (e: any) {
      Alert.alert(
        t('error'),
        e?.response?.data?.detail || e?.message || t('networkError')
      );
    } finally {
      setBusy(null);
    }
  };

  const isPaid = invoice.status === 'paid';
  const isOverdue = invoice.is_overdue;

  return (
    <>
      <Header title={t('invoiceDetails')} showBack />
      <Screen scroll>
        <Card>
          <View style={styles.head}>
            <Text style={styles.invNum}>#{invoice.invoice_number}</Text>
            <StatusBadge
              label={invoice.status_display}
              variant={
                isPaid ? 'success' : isOverdue ? 'danger' : 'warning'
              }
            />
          </View>

          <Text style={styles.desc}>{invoice.description}</Text>

          <View style={styles.amountWrap}>
            <Text style={styles.amountLabel}>{t('amount')}</Text>
            <Text style={styles.amount}>
              {formatCurrency(invoice.amount, invoice.currency)}
            </Text>
          </View>

          <View style={styles.rowSplit}>
            <View>
              <Text style={styles.lineLabel}>{t('issueDate')}</Text>
              <Text style={styles.lineVal}>{formatDate(invoice.issued_at)}</Text>
            </View>
            <View style={{ alignItems: 'flex-end' }}>
              <Text style={styles.lineLabel}>{t('dueDate')}</Text>
              <Text style={styles.lineVal}>{formatDate(invoice.due_date)}</Text>
            </View>
          </View>
          {invoice.paid_at ? (
            <View style={styles.rowSplit}>
              <Text style={styles.lineLabel}>{t('paidAt')}</Text>
              <Text style={[styles.lineVal, { color: colors.success }]}>
                {formatDate(invoice.paid_at)}
              </Text>
            </View>
          ) : null}
        </Card>

        {!isPaid ? (
          <Card style={{ marginTop: spacing.lg, gap: spacing.md }}>
            <Text style={styles.payTitle}>اختر طريقة الدفع</Text>
            <Button
              title={t('payByCard')}
              onPress={payStripe}
              loading={busy === 'stripe'}
            />
            <Input
              label={t('cashNote')}
              value={cashNote}
              onChangeText={setCashNote}
              multiline
            />
            <Button
              title={t('payByCash')}
              variant="outline"
              onPress={payCash}
              loading={busy === 'cash'}
            />
          </Card>
        ) : null}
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
  invNum: {
    fontSize: fontSize.lg,
    fontWeight: fontWeight.bold,
    color: colors.textPrimary,
  },
  desc: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginTop: spacing.sm,
  },
  amountWrap: {
    alignItems: 'center',
    paddingVertical: spacing.lg,
    marginTop: spacing.md,
    borderTopWidth: 1,
    borderBottomWidth: 1,
    borderColor: colors.border,
  },
  amountLabel: {
    fontSize: fontSize.xs,
    color: colors.textMuted,
  },
  amount: {
    fontSize: fontSize.display,
    fontWeight: fontWeight.bold,
    color: colors.brand,
    marginTop: spacing.xs,
  },
  rowSplit: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: spacing.md,
  },
  lineLabel: { fontSize: fontSize.xs, color: colors.textMuted },
  lineVal: {
    fontSize: fontSize.sm,
    color: colors.textPrimary,
    marginTop: 2,
  },
  payTitle: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
    color: colors.textPrimary,
  },
});
