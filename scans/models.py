from django.conf import settings
from django.db import models


class ScanResult(models.TextChoices):
    VALIDE = 'valide', 'Valide'
    DEJA_UTILISE = 'deja_utilise', 'Deja utilise'
    INVALIDE = 'invalide', 'Invalide'


class ScanHistory(models.Model):
    ticket = models.ForeignKey(
        'tickets.Ticket',
        on_delete=models.SET_NULL,
        related_name='scan_histories',
        null=True,
        blank=True,
    )
    scanned_code = models.TextField()
    result = models.CharField(max_length=20, choices=ScanResult.choices)
    message = models.CharField(max_length=255)
    scanner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='scan_histories',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['result']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f'{self.result} - {self.scanner}'
