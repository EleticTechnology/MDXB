import React, { useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';

type Props = TextInputProps & {
  label?: string;
  error?: string | null;
  leftIcon?: React.ComponentProps<typeof Ionicons>['name'];
  isPassword?: boolean;
};

export const Input: React.FC<Props> = ({
  label,
  error,
  leftIcon,
  isPassword,
  style,
  ...rest
}) => {
  const [hidden, setHidden] = useState(!!isPassword);
  const [focused, setFocused] = useState(false);

  return (
    <View style={styles.wrap}>
      {label ? <Text style={styles.label}>{label}</Text> : null}
      <View
        style={[
          styles.inputWrap,
          {
            borderColor: error
              ? colors.danger
              : focused
              ? colors.brand
              : colors.border,
          },
        ]}
      >
        {leftIcon ? (
          <Ionicons
            name={leftIcon}
            size={20}
            color={colors.textSecondary}
            style={{ marginEnd: spacing.sm }}
          />
        ) : null}
        <TextInput
          {...rest}
          onFocus={(e) => {
            setFocused(true);
            rest.onFocus?.(e);
          }}
          onBlur={(e) => {
            setFocused(false);
            rest.onBlur?.(e);
          }}
          secureTextEntry={hidden}
          placeholderTextColor={colors.textMuted}
          style={[styles.input, style]}
        />
        {isPassword ? (
          <Ionicons
            name={hidden ? 'eye-off-outline' : 'eye-outline'}
            size={20}
            color={colors.textSecondary}
            onPress={() => setHidden((h) => !h)}
            suppressHighlighting
          />
        ) : null}
      </View>
      {error ? <Text style={styles.errText}>{error}</Text> : null}
    </View>
  );
};

const styles = StyleSheet.create({
  wrap: { marginBottom: spacing.md, width: '100%' },
  label: {
    fontSize: fontSize.sm,
    fontWeight: fontWeight.medium,
    color: colors.textSecondary,
    marginBottom: spacing.xs,
  },
  inputWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    borderWidth: 1,
    borderRadius: radius.md,
    backgroundColor: colors.card,
    paddingHorizontal: spacing.md,
    minHeight: 48,
  },
  input: {
    flex: 1,
    fontSize: fontSize.md,
    color: colors.textPrimary,
    paddingVertical: spacing.sm,
    textAlign: 'right',
  },
  errText: {
    fontSize: fontSize.xs,
    color: colors.danger,
    marginTop: spacing.xs,
  },
});
