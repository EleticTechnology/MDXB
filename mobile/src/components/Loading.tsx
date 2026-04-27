import React from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { colors } from '@/theme/colors';
import { fontSize, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';

export const Loading: React.FC<{ label?: string }> = ({ label }) => (
  <View style={styles.wrap}>
    <ActivityIndicator size="large" color={colors.brand} />
    <Text style={styles.label}>{label ?? t('loading')}</Text>
  </View>
);

const styles = StyleSheet.create({
  wrap: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.xl,
    gap: spacing.md,
  },
  label: {
    fontSize: fontSize.md,
    color: colors.textSecondary,
  },
});
