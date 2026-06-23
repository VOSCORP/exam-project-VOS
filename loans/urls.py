from django.urls import path
from . import views

urlpatterns = [
    path('', views.application_list, name='application_list'),
    path('apply/', views.apply, name='apply'),
    path('approve/<int:pk>/', views.approve, name='approve'),
    path('reject/<int:pk>/', views.reject, name='reject'),
    path('application/<int:pk>/', views.application_detail, name='application_detail'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('wallet/', views.wallet_view, name='wallet'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('api/notifications/count/', views.notifications_count, name='notifications_count'),
    path('analytics/sql/', views.sql_analytics, name='sql_analytics'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('analytics/explain/', views.explain_plan, name='explain_plan'),
]