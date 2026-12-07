from django.db import models

# Create your models here.

from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        PARTICIPANT = 'participant', 'Участник'
        SPEAKER = 'speaker', 'Докладчик'
        ORGANIZER = 'organizer', 'Организатор'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PARTICIPANT,
        verbose_name='Роль'
    )
    organization = models.CharField(max_length=200, blank=True, verbose_name='Организация / ВУЗ')
    bio = models.TextField(blank=True, verbose_name='О себе (для докладчиков)')

    def is_organizer(self):
        return self.role == self.Role.ORGANIZER or self.is_superuser
