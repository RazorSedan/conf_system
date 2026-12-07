from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .forms import ConferenceForm, TalkForm
from .models import Category, Conference, Registration, Talk
from .services import change_registration_status, register_user_for_conference


class ConferenceListView(ListView):
    model = Conference
    template_name = 'conferences/list.html'
    context_object_name = 'conferences'
    paginate_by = 6

    def get_queryset(self):
        qs = Conference.objects.select_related('category', 'organizer').annotate(
            confirmed_count=Count(
                'registrations',
                filter=Q(registrations__status=Registration.Status.CONFIRMED)
            )
        )
        query = self.request.GET.get('q')
        category = self.request.GET.get('category')
        only_available = self.request.GET.get('available')

        if query:
            qs = qs.filter(Q(title__icontains=query) | Q(description__icontains=query))
        if category:
            qs = qs.filter(category__slug=category)
        if only_available:
            qs = qs.filter(confirmed_count__lt=F('max_participants'))

        return qs.order_by('start_date')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categories'] = Category.objects.all()
        return ctx


class ConferenceDetailView(DetailView):
    model = Conference
    template_name = 'conferences/detail.html'
    context_object_name = 'conference'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        conf = self.object
        ctx['confirmed_count'] = conf.registrations.filter(status=Registration.Status.CONFIRMED).count()
        if self.request.user.is_authenticated:
            ctx['user_registration'] = conf.registrations.filter(user=self.request.user).first()
        return ctx


class ConferenceCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Conference
    form_class = ConferenceForm
    template_name = 'conferences/form.html'
    success_url = reverse_lazy('conferences:list')

    def test_func(self):
        return self.request.user.is_organizer()

    def form_valid(self, form):
        form.instance.organizer = self.request.user
        messages.success(self.request, 'Конференция успешно создана!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_title'] = 'Создание новой конференции'
        return ctx


@login_required
@require_POST
def register_conference_view(request, pk):
    conference = get_object_or_404(Conference, pk=pk)
    try:
        register_user_for_conference(request.user, conference)
        messages.success(request, 'Заявка на участие успешно отправлена!')
    except ValidationError as e:
        messages.error(request, e.message)
    return redirect('conferences:detail', pk=pk)


class TalkCreateView(LoginRequiredMixin, CreateView):
    model = Talk
    form_class = TalkForm
    template_name = 'conferences/form.html'
    success_url = reverse_lazy('conferences:dashboard')

    def form_valid(self, form):
        form.instance.speaker = self.request.user
        messages.success(self.request, 'Заявка на доклад отправлена на модерацию.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_title'] = 'Подача заявки на доклад'
        return ctx


class TalkUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Talk
    form_class = TalkForm
    template_name = 'conferences/form.html'
    success_url = reverse_lazy('conferences:dashboard')

    def test_func(self):
        return self.get_object().speaker == self.request.user

    def form_valid(self, form):
        messages.success(self.request, 'Изменения в докладе сохранены.')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_title'] = 'Редактирование доклада'
        return ctx


class UserDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'conferences/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ctx['my_registrations'] = (
            user.registrations.select_related('conference')
            .prefetch_related('history')
            .order_by('-created_at')
        )
        ctx['my_talks'] = user.talks.select_related('section__conference')
        ctx['notifications'] = user.notifications.order_by('-created_at')[:10]

        if user.is_organizer():
            ctx['pending_registrations'] = Registration.objects.filter(
                conference__organizer=user,
                status=Registration.Status.PENDING
            ).select_related('user', 'conference')
        return ctx


@login_required
def moderate_registration_view(request, pk, new_status):
    reg = get_object_or_404(Registration, pk=pk)
    if reg.conference.organizer != request.user and not request.user.is_superuser:
        messages.error(request, 'У вас нет прав для модерации этой заявки.')
        return redirect('conferences:dashboard')

    if new_status in (Registration.Status.CONFIRMED, Registration.Status.CANCELLED):
        comment = 'Одобрено организатором' if new_status == Registration.Status.CONFIRMED else 'Отклонено организатором'
        change_registration_status(reg, new_status, request.user, comment=comment)
        messages.success(request, f'Статус заявки участника {reg.user.username} обновлён.')
    return redirect('conferences:dashboard')


class OrganizerStatsView(LoginRequiredMixin, UserPassesTestMixin, TemplateView):
    template_name = 'conferences/stats.html'

    def test_func(self):
        return self.request.user.is_organizer()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user_confs = Conference.objects.filter(organizer=self.request.user).annotate(
            total_regs=Count('registrations'),
            confirmed_regs=Count('registrations', filter=Q(registrations__status=Registration.Status.CONFIRMED)),
            approved_talks=Count('sections__talks', filter=Q(sections__talks__status=Talk.Status.APPROVED))
        )
        ctx['conferences'] = user_confs
        ctx['summary'] = user_confs.aggregate(
            avg_capacity=Avg('max_participants'),
            total_participants=Count('registrations', filter=Q(registrations__status=Registration.Status.CONFIRMED))
        )
        return ctx
