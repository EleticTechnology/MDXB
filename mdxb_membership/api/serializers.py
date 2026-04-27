"""DRF serializers for the mobile API."""
from rest_framework import serializers

from members.models import Member, MembershipDocument, User
from payments.models import Invoice, Payment
from payments.subscription_models import Subscription
from cards.models import MembershipCard


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'is_active', 'date_joined']
        read_only_fields = ['id', 'is_active', 'date_joined']


class MembershipDocumentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    doc_type_display = serializers.CharField(source='get_doc_type_display',
                                             read_only=True)

    class Meta:
        model = MembershipDocument
        fields = ['id', 'doc_type', 'doc_type_display', 'file', 'file_url',
                  'uploaded_at']

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None


class MemberSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    documents = MembershipDocumentSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display',
                                           read_only=True)
    age = serializers.IntegerField(read_only=True)

    class Meta:
        model = Member
        fields = [
            'id', 'user', 'membership_number',
            'full_name_ar', 'full_name_en', 'date_of_birth', 'age',
            'address', 'occupation', 'phone',
            'passport_number', 'emirates_id',
            'status', 'status_display', 'rejection_reason',
            'submitted_at', 'reviewed_at',
            'profile_completed', 'initial_payment_done',
            'documents',
        ]
        read_only_fields = ['membership_number', 'status', 'rejection_reason',
                            'submitted_at', 'reviewed_at']


class MemberRegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    full_name_ar = serializers.CharField(max_length=200)
    full_name_en = serializers.CharField(max_length=200, required=False,
                                         allow_blank=True)
    date_of_birth = serializers.DateField()
    address = serializers.CharField()
    occupation = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=20)
    passport_number = serializers.CharField(max_length=30)
    emirates_id = serializers.CharField(max_length=20)

    def validate_email(self, v):
        if User.objects.filter(email=v.lower()).exists():
            raise serializers.ValidationError(
                'هذا البريد الإلكتروني مستخدم بالفعل')
        return v.lower()

    def create(self, validated):
        user = User.objects.create_user(
            email=validated.pop('email'),
            password=validated.pop('password'),
            is_active=True,
        )
        member = Member.objects.create(user=user, **validated)
        return member


class InvoiceSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display',
                                           read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'period_year', 'period_month',
            'amount', 'currency', 'status', 'status_display',
            'issued_at', 'due_date', 'paid_at',
            'description', 'is_overdue',
        ]


class PaymentSerializer(serializers.ModelSerializer):
    method_display = serializers.CharField(source='get_method_display',
                                           read_only=True)
    status_display = serializers.CharField(source='get_status_display',
                                           read_only=True)

    class Meta:
        model = Payment
        fields = [
            'id', 'invoice', 'method', 'method_display',
            'status', 'status_display', 'amount', 'currency',
            'cash_received_by', 'cash_reference',
            'created_at', 'approved_at',
        ]


class MembershipCardSerializer(serializers.ModelSerializer):
    front_image_url = serializers.SerializerMethodField()
    back_image_url = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display',
                                           read_only=True)
    is_valid = serializers.BooleanField(read_only=True)

    class Meta:
        model = MembershipCard
        fields = [
            'id', 'serial', 'issued_at', 'expires_at',
            'status', 'status_display',
            'front_image_url', 'back_image_url', 'pdf_url',
            'qr_data', 'is_valid',
        ]

    def _abs(self, field):
        request = self.context.get('request')
        if field and request:
            return request.build_absolute_uri(field.url)
        return None

    def get_front_image_url(self, obj):
        return self._abs(obj.front_image)

    def get_back_image_url(self, obj):
        return self._abs(obj.back_image)

    def get_pdf_url(self, obj):
        return self._abs(obj.pdf_file)


class SubscriptionSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display',
                                           read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    renews_in_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = Subscription
        fields = [
            'id', 'stripe_subscription_id', 'status', 'status_display',
            'amount', 'currency', 'current_period_start',
            'current_period_end', 'cancel_at_period_end',
            'started_at', 'is_active', 'renews_in_days',
        ]
