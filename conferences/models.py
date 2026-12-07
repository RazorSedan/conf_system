from django.db import models

# Create your models here.

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

# 1. Тематические категории (IT, Наука, Бизнес и т.д.)
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название категории')
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name

# 2. Конференции (Мероприятия)
class Conference(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Черновик'
        PUBLISHED = 'published', 'Опубликована'
        FINISHED = 'finished', 'Завершена'

    title = models.CharField(max_length=255, verbose_name='Название конференции')
    description = models.TextField(verbose_name='Описание')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='conferences')
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='organized_conferences')
    start_date = models.DateTimeField(verbose_name='Дата начала')
    end_date = models.DateTimeField(verbose_name='Дата окончания')
    registration_deadline = models.DateTimeField(verbose_name='Дедлайн регистрации')
    max_participants = models.PositiveIntegerField(default=100, verbose_name='Лимит участников')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    banner = models.ImageField(upload_to='banners/', blank=True, null=True)

    def clean(self):
        if self.end_date <= self.start_date:
            raise ValidationError('Дата окончания должна быть позже даты начала.')
        if self.registration_deadline > self.start_date:
            raise ValidationError('Дедлайн регистрации не может быть позже начала конференции.')

    def __str__(self):
        return self.title

# 3. Секции / Залы внутри конференции
class Section(models.Model):
    conference = models.ForeignKey(Conference, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=200, verbose_name='Название секции')
    room = models.CharField(max_length=100, verbose_name='Аудитория / Зал')
    moderator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f'{self.conference.title} — {self.title}'

# 4. Доклады и программа выступлений
class Talk(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'На рассмотрении'
        APPROVED = 'approved', 'Одобрен'
        REJECTED = 'rejected', 'Отклонён'

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='talks')
    speaker = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='talks')
    title = models.CharField(max_length=255, verbose_name='Тема доклада')
    abstract = models.TextField(verbose_name='Аннотация')
    presentation_file = models.FileField(upload_to='presentations/', blank=True, null=True)
    start_time = models.DateTimeField(verbose_name='Время начала выступления')
    duration_minutes = models.PositiveIntegerField(default=20, verbose_name='Длительность (мин)')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    def __str__(self):
        return self.title

# 5. Регистрация участников на конференцию
class Registration(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Ожидает подтверждения'
        CONFIRMED = 'confirmed', 'Подтверждена'
        CANCELLED = 'cancelled', 'Отменена'

    conference = models.ForeignKey(Conference, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    ticket_code = models.CharField(max_length=32, unique=True, blank=True)

    class Meta:
        unique_together = ('conference', 'user')  # Защита от дублирования заявок

# 6. История изменения статусов заявок (требование продвинутого уровня)
class RegistrationStatusHistory(models.Model):
    registration = models.ForeignKey(Registration, on_delete=models.CASCADE, related_name='history')
    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    comment = models.CharField(max_length=255, blank=True)

# 7. Избранные доклады (персональная программа участника)
class FavoriteTalk(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorite_talks')
    talk = models.ForeignKey(Talk, on_delete=models.CASCADE, related_name='favorited_by')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'talk')

# 8. Уведомления внутри приложения
class Notification(models.Model):
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField(verbose_name='Текст уведомления')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
