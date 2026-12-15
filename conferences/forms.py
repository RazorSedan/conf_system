from datetime import timedelta
from django import forms
from django.core.exceptions import ValidationError
from .models import Conference, Talk

class ConferenceForm(forms.ModelForm):
    class Meta:
        model = Conference
        fields = [
            'title', 'category', 'description', 'start_date',
            'end_date', 'registration_deadline', 'max_participants', 'status', 'banner'
        ]
        labels = {
            'title': 'Название конференции',
            'category': 'Тематическая категория',
            'description': 'Описание мероприятия',
            'start_date': 'Дата и время начала',
            'end_date': 'Дата и время окончания',
            'registration_deadline': 'Дедлайн регистрации',
            'max_participants': 'Максимум участников',
            'status': 'Статус публикации',
            'banner': 'Обложка (баннер)',
        }
        widgets = {
            'start_date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'registration_deadline': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'


class TalkForm(forms.ModelForm):
    class Meta:
        model = Talk
        fields = ['section', 'title', 'abstract', 'presentation_file', 'start_time', 'duration_minutes']
        labels = {
            'section': 'Секция конференции',
            'title': 'Тема доклада',
            'abstract': 'Краткая аннотация',
            'presentation_file': 'Файл презентации (PDF / PPTX)',
            'start_time': 'Время начала выступления',
            'duration_minutes': 'Длительность (в минутах)',
        }
        widgets = {
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'

    def clean(self):
        cleaned_data = super().clean()
        section = cleaned_data.get('section')
        start_time = cleaned_data.get('start_time')
        duration = cleaned_data.get('duration_minutes')

        if section and start_time and duration:
            end_time = start_time + timedelta(minutes=duration)
            conf = section.conference

            # 1. Проверка попадания в даты конференции
            if start_time < conf.start_date or end_time > conf.end_date:
                raise ValidationError('Время доклада выходит за рамки проведения конференции.')

            # 2. Проверка накладок с другими одобренными докладами в этой секции
            existing_talks = Talk.objects.filter(section=section).exclude(status=Talk.Status.REJECTED)
            if self.instance.pk:
                existing_talks = existing_talks.exclude(pk=self.instance.pk)

            for talk in existing_talks:
                talk_end = talk.start_time + timedelta(minutes=talk.duration_minutes)
                if start_time < talk_end and end_time > talk.start_time:
                    raise ValidationError(
                        f'Время пересекается с докладом «{talk.title}» '
                        f'({talk.start_time:%H:%M}–{talk_end:%H:%M}).'
                    )
        return cleaned_data
