import React from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  ViewStyle,
} from 'react-native';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';

type Variant = 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';

type Props = {
  title: string;
  onPress?: () => void;
  loading?: boolean;
  disabled?: boolean;
  variant?: Variant;
  fullWidth?: boolean;
  style?: ViewStyle;
  icon?: React.ReactNode;
};

export const Button: React.FC<Props> = ({
  title,
  onPress,
  loading,
  disabled,
  variant = 'primary',
  fullWidth = true,
  style,
  icon,
}) => {
  const isDisabled = disabled || loading;
  const styleByVariant = {
    primary: { bg: colors.brand, fg: '#fff', border: colors.brand },
    secondary: { bg: '#fff', fg: colors.brand, border: colors.brand },
    outline: { bg: 'transparent', fg: colors.brand, border: colors.brand },
    danger: { bg: colors.danger, fg: '#fff', border: colors.danger },
    ghost: { bg: 'transparent', fg: colors.brand, border: 'transparent' },
  }[variant];

  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={isDisabled}
      style={({ pressed }) => [
        styles.btn,
        {
          backgroundColor: styleByVariant.bg,
          borderColor: styleByVariant.border,
          width: fullWidth ? '100%' : undefined,
          opacity: isDisabled ? 0.6 : pressed ? 0.85 : 1,
        },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={styleByVariant.fg} />
      ) : (
        <>
          {icon}
          <Text style={[styles.label, { color: styleByVariant.fg }]}>
            {title}
          </Text>
        </>
      )}
    </Pressable>
  );
};

const styles = StyleSheet.create({
  btn: {
    minHeight: 48,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
    borderRadius: radius.md,
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.sm,
  },
  label: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
  },
});
