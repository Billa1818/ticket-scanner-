from django.contrib.auth import get_user_model
from rest_framework import serializers

from tickets.models import Ticket, TicketType

from .models import ScanHistory, ScanResult

User = get_user_model()


class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email')


class TicketScanSerializer(serializers.ModelSerializer):
    scanned_by = UserBriefSerializer(read_only=True)

    class Meta:
        model = Ticket
        fields = ('id', 'numero_ticket', 'ticket_type', 'status', 'scanned_at', 'scanned_by')


class ScanRequestSerializer(serializers.Serializer):
    code_qr = serializers.CharField(trim_whitespace=True, allow_blank=False)


class ScanHistoryTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ('id', 'numero_ticket', 'ticket_type', 'status')


class ScanHistorySerializer(serializers.ModelSerializer):
    ticket = ScanHistoryTicketSerializer(read_only=True)
    scanner = UserBriefSerializer(read_only=True)

    class Meta:
        model = ScanHistory
        fields = ('id', 'ticket', 'scanned_code', 'result', 'message', 'scanner', 'created_at')


def validate_scan_result(value):
    if value not in ScanResult.values:
        raise serializers.ValidationError('Resultat de scan invalide.')
    return value


def validate_ticket_type(value):
    if value not in TicketType.values:
        raise serializers.ValidationError('Type de ticket invalide.')
    return value
