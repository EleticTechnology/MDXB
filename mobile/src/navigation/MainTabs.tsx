/**
 * Tabs السفلية للأعضاء المعتمدين.
 */
import React from 'react';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { Ionicons } from '@expo/vector-icons';
import { DashboardScreen } from '@/screens/member/DashboardScreen';
import { InvoicesScreen } from '@/screens/member/InvoicesScreen';
import { ProfileScreen } from '@/screens/member/ProfileScreen';
import { colors } from '@/theme/colors';
import { t } from '@/utils/i18n';

const Tab = createBottomTabNavigator();

export const MainTabs: React.FC = () => {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: colors.brand,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: {
          borderTopColor: colors.border,
          paddingTop: 4,
          height: 60,
          paddingBottom: 6,
        },
        tabBarLabelStyle: { fontSize: 11 },
        tabBarIcon: ({ color, size }) => {
          const iconMap: Record<string, React.ComponentProps<typeof Ionicons>['name']> = {
            DashboardTab: 'home',
            InvoicesTab: 'receipt',
            ProfileTab: 'person',
          };
          return (
            <Ionicons name={iconMap[route.name]} size={size} color={color} />
          );
        },
      })}
    >
      <Tab.Screen
        name="DashboardTab"
        component={DashboardScreen}
        options={{ title: t('dashboard') }}
      />
      <Tab.Screen
        name="InvoicesTab"
        component={InvoicesScreen}
        options={{ title: t('invoices') }}
      />
      <Tab.Screen
        name="ProfileTab"
        component={ProfileScreen}
        options={{ title: t('profile') }}
      />
    </Tab.Navigator>
  );
};
