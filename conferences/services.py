# conferences/services.py
import uuid
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Registration, RegistrationStatusHistory, Notification

@transaction.atomic
def register_user_for_conference(user, conference):
    if conference.registration_deadline < timezone.now():
        raise ValidationError('Срок регистрации на конференцию истёк.')

    active_count = conference.registrations.exclude(status=Registration.Status.CANCELLED).count()
    if active_count >= conference.max_participants:
        raise ValidationError('Свободные места на конференцию закончились.')

    reg, created = Registration.objects.get_or_create(
        conference=conference,
        user=user,
        defaults={'ticket_code': uuid.uuid4().hex[:12].upper()}
    )
    if not created:
        raise ValidationError('Вы уже подали заявку на эту конференцию.')

    RegistrationStatusHistory.objects.create(
        registration=reg,
        old_status='none',
        new_status=reg.status,
        changed_by=user,
        comment='Первичная подача заявки'
    )
    return reg

@transaction.atomic
def change_registration_status(registration, new_status, actor, comment=''):
    old_status = registration.status
    if old_status == new_status:
        return registration

    registration.status = new_status
    registration.save(update_fields=['status'])

    RegistrationStatusHistory.objects.create(
        registration=registration,
        old_status=old_status,
        new_status=new_status,
        changed_by=actor,
        comment=comment
    )
    Notification.objects.create(
        recipient=registration.user,
        message=f'Статус вашей заявки на «{registration.conference.title}» изменён на: {registration.get_status_display()}.'
    )
    return registration
