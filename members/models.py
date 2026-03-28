from django.db import models
from django.contrib.auth.models import AbstractUser
class Member(models.Model):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('treasurer', 'Treasurer'),
        ('member', 'Member'),
    )

    name = models.CharField(max_length=100)  
    phone_number = models.CharField(max_length=15, unique=True)
    email = models.EmailField(blank=True, null=True)

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')

    total_contributions = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    is_active = models.BooleanField(default=True)
    join_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name if self.name else self.name

class User(AbstractUser):
    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('treasurer', 'Treasurer'),
        ('member', 'Member'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='member')

    def __str__(self):
        return f"{self.username} ({self.role})"
