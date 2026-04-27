/**
 * شجرة التنقل الرئيسية. تختار stack حسب حالة المستخدم:
 * - غير مسجّل دخول → AuthStack (Login/Register)
 * - مسجّل + status=pending → UploadDocumentsStack
 * - مسجّل + status=review/rejected → ApplicationStatusStack
 * - مسجّل + status=approved → MainTabs
 */
import React from 'react';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { useAuth } from '@/context/AuthContext';
import { SplashScreen } from '@/screens/auth/SplashScreen';
import { LoginScreen } from '@/screens/auth/LoginScreen';
import { RegisterScreen } from '@/screens/auth/RegisterScreen';
import { UploadDocumentsScreen } from '@/screens/auth/UploadDocumentsScreen';
import { ApplicationStatusScreen } from '@/screens/auth/ApplicationStatusScreen';
import { MainTabs } from './MainTabs';
import { CardScreen } from '@/screens/member/CardScreen';
import { InvoiceDetailScreen } from '@/screens/member/InvoiceDetailScreen';
import { SubscriptionScreen } from '@/screens/member/SubscriptionScreen';

const Stack = createNativeStackNavigator();

const RootNavigator: React.FC = () => {
  const { loading, isAuthenticated, member } = useAuth();

  if (loading) return <SplashScreen />;

  // اختيار الستاك المناسب
  const renderStack = () => {
    if (!isAuthenticated || !member) {
      return (
        <>
          <Stack.Screen name="Login" component={LoginScreen} />
          <Stack.Screen name="Register" component={RegisterScreen} />
        </>
      );
    }

    switch (member.status) {
      case 'pending':
        return (
          <Stack.Screen
            name="UploadDocuments"
            component={UploadDocumentsScreen}
          />
        );
      case 'review':
      case 'rejected':
        return (
          <Stack.Screen
            name="ApplicationStatus"
            component={ApplicationStatusScreen}
          />
        );
      case 'approved':
      default:
        return (
          <>
            <Stack.Screen name="MainTabs" component={MainTabs} />
            <Stack.Screen name="Card" component={CardScreen} />
            <Stack.Screen name="InvoiceDetail" component={InvoiceDetailScreen} />
            <Stack.Screen name="Subscription" component={SubscriptionScreen} />
          </>
        );
    }
  };

  return (
    <Stack.Navigator screenOptions={{ headerShown: false }}>
      {renderStack()}
    </Stack.Navigator>
  );
};

export default RootNavigator;
