import React from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  View,
  ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { colors } from '@/theme/colors';
import { spacing } from '@/theme/typography';

type Props = {
  scroll?: boolean;
  children: React.ReactNode;
  contentStyle?: ViewStyle;
  refreshControl?: React.ReactElement;
  noPadding?: boolean;
};

export const Screen: React.FC<Props> = ({
  scroll,
  children,
  contentStyle,
  refreshControl,
  noPadding,
}) => {
  const Inner = scroll ? ScrollView : View;
  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      >
        <Inner
          style={{ flex: 1 }}
          {...(scroll
            ? {
                contentContainerStyle: [
                  noPadding ? null : styles.content,
                  contentStyle,
                ],
                refreshControl,
                showsVerticalScrollIndicator: false,
              }
            : {
                style: [
                  { flex: 1 },
                  noPadding ? null : styles.content,
                  contentStyle,
                ],
              })}
        >
          {children}
        </Inner>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.bg },
  content: {
    padding: spacing.lg,
    flexGrow: 1,
  },
});
