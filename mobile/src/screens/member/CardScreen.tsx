import React, { useCallback, useEffect, useState } from 'react';
import {
  Image,
  Linking,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import QRCode from 'react-native-qrcode-svg';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { EmptyState } from '@/components/EmptyState';
import { Screen } from '@/components/Screen';
import { memberService, MembershipCard } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';
import { formatDate } from '@/utils/format';

export const CardScreen: React.FC = () => {
  const [cards, setCards] = useState<MembershipCard[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      const d = await memberService.cards();
      setCards(d);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <Loading />;

  const active = cards.find((c) => c.status === 'active');

  return (
    <>
      <Header title={t('card')} showBack />
      <Screen
        scroll
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => {
              setRefreshing(true);
              load();
            }}
          />
        }
      >
        {!active ? (
          <EmptyState
            icon="card-outline"
            title={t('noActiveCard')}
            subtitle="لم يتم إصدار البطاقة بعد. سيتم إصدارها بعد الموافقة على عضويتك."
          />
        ) : (
          <>
            {active.front_image_url ? (
              <View style={{ marginBottom: spacing.lg }}>
                <Text style={styles.label}>{t('cardFront')}</Text>
                <Image
                  source={{ uri: active.front_image_url }}
                  style={styles.cardImg}
                  resizeMode="contain"
                />
              </View>
            ) : null}

            {active.back_image_url ? (
              <View style={{ marginBottom: spacing.lg }}>
                <Text style={styles.label}>{t('cardBack')}</Text>
                <Image
                  source={{ uri: active.back_image_url }}
                  style={styles.cardImg}
                  resizeMode="contain"
                />
              </View>
            ) : null}

            <Card style={{ alignItems: 'center', marginBottom: spacing.lg }}>
              <Text style={styles.label}>{t('showQR')}</Text>
              <View style={{ marginVertical: spacing.md }}>
                <QRCode
                  value={active.qr_data || active.serial}
                  size={180}
                  color={colors.textPrimary}
                  backgroundColor="#fff"
                />
              </View>
              <Text style={styles.serial}>{active.serial}</Text>
              <Text style={styles.expiresLine}>
                {t('cardExpires')}: {formatDate(active.expires_at)}
              </Text>
            </Card>

            {active.pdf_url ? (
              <Button
                title={t('downloadCard')}
                variant="outline"
                onPress={() => Linking.openURL(active.pdf_url!)}
              />
            ) : null}
          </>
        )}
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  label: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    fontWeight: fontWeight.semibold,
    marginBottom: spacing.sm,
  },
  cardImg: {
    width: '100%',
    height: 220,
    borderRadius: 12,
    backgroundColor: colors.border,
  },
  serial: {
    fontSize: fontSize.lg,
    fontWeight: fontWeight.bold,
    color: colors.textPrimary,
    marginTop: spacing.sm,
  },
  expiresLine: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginTop: spacing.xs,
  },
});
