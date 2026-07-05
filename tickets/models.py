from django.conf import settings
from django.db import models


class TicketType(models.TextChoices):
    STANDARD = 'standard', 'Standard'
    VIP = 'vip', 'VIP'
    VIP_10 = 'vip_10', 'VIP 10'


class TicketStatus(models.TextChoices):
    NON_UTILISE = 'non_utilise', 'Non utilise'
    UTILISE = 'utilise', 'Utilise'


class TicketImport(models.Model):
    file_name = models.CharField(max_length=255)
    ticket_type = models.CharField(max_length=20, choices=TicketType.choices)
    imported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='ticket_imports',
    )
    total_rows = models.PositiveIntegerField(default=0)
    valid_rows = models.PositiveIntegerField(default=0)
    rejected_rows = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.file_name} ({self.ticket_type})'


class Ticket(models.Model):
    numero_ticket = models.CharField(max_length=100)
    code_qr = models.TextField(unique=True)
    ticket_type = models.CharField(max_length=20, choices=TicketType.choices)
    status = models.CharField(
        max_length=20,
        choices=TicketStatus.choices,
        default=TicketStatus.NON_UTILISE,
    )
    import_batch = models.ForeignKey(
        TicketImport,
        on_delete=models.CASCADE,
        related_name='tickets',
        null=True,
        blank=True,
    )
    scanned_at = models.DateTimeField(null=True, blank=True)
    scanned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='scanned_tickets',
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_tickets',
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['ticket_type']),
            models.Index(fields=['status']),
            models.Index(fields=['scanned_at']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['numero_ticket', 'ticket_type'],
                name='unique_numero_ticket_per_type'
            )
        ]

    def __str__(self):
        return self.numero_ticket
