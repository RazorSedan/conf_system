from django.urls import path
from . import views

app_name = 'conferences'

urlpatterns = [
    path('', views.ConferenceListView.as_view(), name='list'),
    path('conference/<int:pk>/', views.ConferenceDetailView.as_view(), name='detail'),
    path('conference/create/', views.ConferenceCreateView.as_view(), name='create'),
    path('conference/<int:pk>/register/', views.register_conference_view, name='register'),
    path('talk/submit/', views.TalkCreateView.as_view(), name='talk_submit'),
    path('talk/<int:pk>/edit/', views.TalkUpdateView.as_view(), name='talk_edit'),
    path('dashboard/', views.UserDashboardView.as_view(), name='dashboard'),
    path('organizer/stats/', views.OrganizerStatsView.as_view(), name='stats'),
    path('registration/<int:pk>/status/<str:new_status>/', views.moderate_registration_view, name='moderate_reg'),
]
