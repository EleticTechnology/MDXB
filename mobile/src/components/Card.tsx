import React from 'react';
import { StyleSheet, View, ViewProps } from 'react-native';
import { colors } from '@/theme/colors';
import { radius, shadows, spacing } from '@/theme/typography';

export const Card: React.FC<ViewProps & { children: React.ReactNode }> = ({
  style,
  children,
  ...rest
}) => (
  <View {...rest} style={[styles.card, style]}>
    {children}
  </View>
);

const styles = StyleSheet.create({
  card: {
    backgroundColor: colors.card,
    borderRadius: radius.lg,
    padding: spacing.lg,
    ...shadows.card,
  },
});
