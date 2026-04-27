import React from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';

export const SplashScreen: React.FC = () => (
  <LinearGradient
    colors={[colors.brand, colors.brandDark]}
    style={styles.wrap}
  >
    <View style={styles.logoCircle}>
      <Text style={styles.logoText}>المريخ</Text>
    </View>
    <Text style={styles.title}>{t('appName')}</Text>
    <Text style={styles.subtitle}>{t('appSubtitle')}</Text>
    <ActivityIndicator
      color="#fff"
      size="large"
      style={{ marginTop: spacing.xl }}
    />
  </LinearGradient>
);

const styles = StyleSheet.create({
  wrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xl,
  },
  logoCircle: {
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: '#fff',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.xl,
  },
  logoText: {
    fontSize: fontSize.xxl,
    fontWeight: fontWeight.bold,
    color: colors.brand,
  },
  title: {
    fontSize: fontSize.xxl,
    fontWeight: fontWeight.bold,
    color: '#fff',
    marginTop: spacing.md,
    textAlign: 'center',
  },
  subtitle: {
    fontSize: fontSize.md,
    color: 'rgba(255,255,255,0.8)',
    marginTop: spacing.xs,
  },
});
