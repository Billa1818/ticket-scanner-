from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Ticket, TicketImport, TicketStatus, TicketType

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email')


class TicketSerializer(serializers.ModelSerializer):
    scanned_by = UserBriefSerializer(read_only=True)
    created_by = UserBriefSerializer(read_only=True)
    import_batch = serializers.PrimaryKeyRelatedField(
        queryset=TicketImport.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Ticket
        fields = (
            'id',
            'numero_ticket',
            'code_qr',
            'ticket_type',
            'status',
            'import_batch',
            'scanned_at',
            'scanned_by',
            'created_by',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'scanned_at', 'scanned_by', 'created_by', 'created_at', 'updated_at')

    def validate_ticket_type(self, value):
        if value not in TicketType.values:
            raise serializers.ValidationError('Type de ticket invalide.')
        return value

    def validate_status(self, value):
        if value not in TicketStatus.values:
            raise serializers.ValidationError('Statut invalide.')
        return value


class TicketBulkDeleteSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
    )


class TicketImportSerializer(serializers.ModelSerializer):
    imported_by = UserBriefSerializer(read_only=True)

    class Meta:
        model = TicketImport
        fields = (
            'id',
            'file_name',
            'ticket_type',
            'imported_by',
            'total_rows',
            'valid_rows',
            'rejected_rows',
            'created_at',
        )
        read_only_fields = fields


class TicketImportUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    ticket_type = serializers.ChoiceField(choices=TicketType.choices)
