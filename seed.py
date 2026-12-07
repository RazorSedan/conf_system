import os
import django
from datetime import timedelta
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'conf_system.settings')
django.setup()

from users.models import User
from conferences.models import Category, Conference, Section, Talk, Registration
from conferences.services import register_user_for_conference, change_registration_status

def run():
    # 1. Создание пользователей для разных ролей
    org, _ = User.objects.get_or_create(
        username='organizer_ivan',
        defaults={'email': 'org@bgitu.ru', 'role': User.Role.ORGANIZER, 'first_name': 'Иван', 'last_name': 'Организаторов', 'organization': 'БГИТУ'}
    )
    org.set_password('pass12345')
    org.save()

    speaker, _ = User.objects.get_or_create(
        username='speaker_anna',
        defaults={'email': 'anna@tech.ru', 'role': User.Role.SPEAKER, 'first_name': 'Анна', 'last_name': 'Смирнова', 'organization': 'IT-Лаборатория'}
    )
    speaker.set_password('pass12345')
    speaker.save()

    participant, _ = User.objects.get_or_create(
        username='student_alex',
        defaults={'email': 'alex@mail.ru', 'role': User.Role.PARTICIPANT, 'first_name': 'Алексей', 'last_name': 'Петров', 'organization': 'БГИТУ'}
    )
    participant.set_password('pass12345')
    participant.save()

    # 2. Категории
    cat_it, _ = Category.objects.get_or_create(name='Разработка и Python', slug='python-dev')
    cat_ai, _ = Category.objects.get_or_create(name='Искусственный интеллект', slug='ai-ml')

    now = timezone.now()

    # 3. Конференции
    conf1, _ = Conference.objects.get_or_create(
        title='Bryansk Python Conf 2026',
        defaults={
            'description': 'Ежегодная конференция по веб-разработке на Django, архитектуре высоконагруженных систем и анализу данных.',
            'category': cat_it,
            'organizer': org,
            'start_date': now + timedelta(days=10),
            'end_date': now + timedelta(days=10, hours=8),
            'registration_deadline': now + timedelta(days=9),
            'max_participants': 50,
            'status': Conference.Status.PUBLISHED,
        }
    )

    conf2, _ = Conference.objects.get_or_create(
        title='Нейросети в инженерных задачах',
        defaults={
            'description': 'Практический форум по применению машинного обучения, компьютерного зрения и LLM в промышленности.',
            'category': cat_ai,
            'organizer': org,
            'start_date': now + timedelta(days=20),
            'end_date': now + timedelta(days=20, hours=6),
            'registration_deadline': now + timedelta(days=18),
            'max_participants': 30,
            'status': Conference.Status.PUBLISHED,
        }
    )

    # 4. Секции и доклады
    sec1, _ = Section.objects.get_or_create(
        conference=conf1, title='Backend и архитектура БД', room='Аудитория 214', defaults={'moderator': org}
    )
    Talk.objects.get_or_create(
        section=sec1,
        title='Оптимизация сложных запросов в Django ORM',
        defaults={
            'speaker': speaker,
            'abstract': 'Разбор select_related, prefetch_related, аннотаций и профилирования SQL.',
            'start_time': conf1.start_date + timedelta(hours=1),
            'duration_minutes': 30,
            'status': Talk.Status.APPROVED,
        }
    )

    # 5. Тестовая регистрация и смена статуса для демонстрации истории
    if not Registration.objects.filter(conference=conf1, user=participant).exists():
        reg = register_user_for_conference(participant, conf1)
        change_registration_status(reg, Registration.Status.CONFIRMED, org, comment='Подтверждено организатором')

    print('База успешно заполнена! Тестовые аккаунты (пароль pass12345): organizer_ivan, speaker_anna, student_alex.')

if __name__ == '__main__':
    run()
