from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework.authtoken.models import Token


@receiver(post_save, sender=User)
def revoke_token_with_password(instance, created, **kwargs):
    """A new password signs apps out, whoever set it and wherever.

    Django keeps the new password in ``_password`` until it is saved.
    """
    if not created and instance._password is not None:
        Token.objects.filter(user=instance).delete()
