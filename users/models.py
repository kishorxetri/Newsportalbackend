from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User model with role-based access."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        JOURNALIST = 'journalist', 'Journalist'
        READER = 'reader', 'Reader'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.READER,
    )
    bio = models.TextField(blank=True, default='')

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_journalist(self):
        return self.role == self.Role.JOURNALIST

    @property
    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_superuser
