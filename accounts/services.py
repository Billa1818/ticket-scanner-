from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def build_password_reset_url(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return settings.PASSWORD_RESET_CONFIRM_URL.format(uid=uid, token=token)


def send_password_reset_email(user):
    reset_url = build_password_reset_url(user)
    message = (
        'Bonjour,\n\n'
        'Un lien de definition ou reinitialisation de mot de passe a ete genere pour votre compte scanner.\n\n'
        f'{reset_url}\n\n'
        'Si vous n etes pas a l origine de cette demande, ignorez cet email.'
    )
    send_mail(
        subject='Definition de votre mot de passe scanner',
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
    return reset_url
