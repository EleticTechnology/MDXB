import React, { useState } from 'react';
import {
  Alert,
  Image,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as ImagePicker from 'expo-image-picker';
import { Screen } from '@/components/Screen';
import { Header } from '@/components/Header';
import { Card } from '@/components/Card';
import { Button } from '@/components/Button';
import { Loading } from '@/components/Loading';
import { useAuth } from '@/context/AuthContext';
import { memberService, MembershipDocument } from '@/services/member';
import { colors } from '@/theme/colors';
import { fontSize, fontWeight, radius, spacing } from '@/theme/typography';
import { t } from '@/utils/i18n';

type DocSlot = {
  key: MembershipDocument['doc_type'];
  labelKey: string;
  icon: React.ComponentProps<typeof Ionicons>['name'];
};

const SLOTS: DocSlot[] = [
  { key: 'photo', labelKey: 'docPhoto', icon: 'person-circle-outline' },
  { key: 'passport', labelKey: 'docPassport', icon: 'airplane-outline' },
  { key: 'eid_front', labelKey: 'docEidFront', icon: 'card-outline' },
  { key: 'eid_back', labelKey: 'docEidBack', icon: 'card-outline' },
  { key: 'residency', labelKey: 'docResidency', icon: 'document-attach-outline' },
];

export const UploadDocumentsScreen: React.FC = () => {
  const { member, refresh, logout } = useAuth();
  const [busy, setBusy] = useState<string | null>(null);

  if (!member) return <Loading />;

  const uploadedByType: Record<string, MembershipDocument | undefined> = {};
  member.documents?.forEach((d) => {
    uploadedByType[d.doc_type] = d;
  });

  const pick = async (slot: DocSlot) => {
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      Alert.alert(t('error'), 'يلزم إذن الوصول للصور');
      return;
    }
    const r = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.8,
      allowsEditing: false,
    });
    if (r.canceled || !r.assets?.[0]) return;
    const asset = r.assets[0];
    setBusy(slot.key);
    try {
      const name =
        asset.fileName ||
        `${slot.key}.${(asset.uri.split('.').pop() || 'jpg').toLowerCase()}`;
      const mime = asset.mimeType || 'image/jpeg';
      await memberService.uploadDocument(slot.key, asset.uri, name, mime);
      await refresh();
    } catch (e: any) {
      Alert.alert(
        t('error'),
        e?.response?.data?.detail || e?.message || t('networkError')
      );
    } finally {
      setBusy(null);
    }
  };

  const allUploaded = SLOTS.every((s) => uploadedByType[s.key]);

  return (
    <>
      <Header
        title={t('submitDocuments')}
        right={
          <Pressable onPress={logout} hitSlop={10}>
            <Ionicons name="log-out-outline" size={22} color={colors.brand} />
          </Pressable>
        }
      />
      <Screen scroll>
        <Text style={styles.intro}>
          ارفع المستندات الخمسة التالية بصور واضحة. ستُراجَع من قِبل الإدارة.
        </Text>
        {SLOTS.map((slot) => {
          const doc = uploadedByType[slot.key];
          return (
            <Card key={slot.key} style={{ marginBottom: spacing.md }}>
              <View style={styles.row}>
                <View style={styles.iconWrap}>
                  <Ionicons name={slot.icon} size={28} color={colors.brand} />
                </View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.docLabel}>{t(slot.labelKey)}</Text>
                  <Text
                    style={[
                      styles.docStatus,
                      { color: doc ? colors.success : colors.textMuted },
                    ]}
                  >
                    {doc ? `✓ ${t('uploaded')}` : t('notUploaded')}
                  </Text>
                </View>
                {doc?.file_url ? (
                  <Image source={{ uri: doc.file_url }} style={styles.thumb} />
                ) : null}
              </View>
              <Button
                title={doc ? 'إعادة الرفع' : t('pickFromGallery')}
                variant={doc ? 'outline' : 'primary'}
                loading={busy === slot.key}
                onPress={() => pick(slot)}
                style={{ marginTop: spacing.md }}
              />
            </Card>
          );
        })}

        {allUploaded ? (
          <Card style={styles.successCard}>
            <Ionicons name="checkmark-circle" size={32} color={colors.success} />
            <Text style={styles.successText}>
              تم رفع جميع المستندات. طلبك قيد المراجعة من الإدارة.
            </Text>
          </Card>
        ) : null}
      </Screen>
    </>
  );
};

const styles = StyleSheet.create({
  intro: {
    fontSize: fontSize.sm,
    color: colors.textSecondary,
    marginBottom: spacing.lg,
    lineHeight: 22,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  iconWrap: {
    width: 48,
    height: 48,
    borderRadius: radius.md,
    backgroundColor: '#fee2e2',
    alignItems: 'center',
    justifyContent: 'center',
  },
  docLabel: {
    fontSize: fontSize.md,
    fontWeight: fontWeight.semibold,
    color: colors.textPrimary,
  },
  docStatus: {
    fontSize: fontSize.xs,
    marginTop: 2,
  },
  thumb: {
    width: 48,
    height: 48,
    borderRadius: radius.sm,
    backgroundColor: colors.border,
  },
  successCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: '#d1fae5',
    marginTop: spacing.lg,
  },
  successText: {
    flex: 1,
    color: colors.success,
    fontWeight: fontWeight.semibold,
  },
});
