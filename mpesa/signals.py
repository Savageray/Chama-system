from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Contribution

@receiver(post_save, sender=Contribution)
def update_member_total(sender, instance, created, **kwargs):
    if created:
        member = instance.member
        member.total_contributions += instance.amount
        member.save()
