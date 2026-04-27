import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';

type Variant = 'success' | 'warning' | 'danger' | 'info' | 'neutral';

type Props = {
  label: string;
  variant?: Variant;
};

const map: Record<Variant, { bg: string; fg: string }> = {
  success: { bg: '#d1fae5', fg: colors.success },
  warning: { bg: '#fef3c7', fg: '#92400e' },
  danger: { bg: '#fee2e2', fg: colors.danger },
  info: { bg: '#dbeafe', fg: colors.info },
  neutral: { bg: '#e5e7eb', fg: colors.textSecondary },
};

export const StatusBadge: React.FC<Props> = ({ label, variant = 'neutral' }) => {
  const { bg, fg } = map[variant];
  return (
    <View style={[styles.badge, { backgroundColor: bg }]}>
      <Text style={[styles.text, { color: fg }]}>{label}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  badge: {
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs,
    borderRadius: radius.pill,
  },
  text: {
    fontSize: fontSize.xs,
    fontWeight: fontWeight.semibold,
  },
});
