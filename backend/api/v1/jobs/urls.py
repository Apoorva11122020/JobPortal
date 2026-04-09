"""
Jobs API URL Configuration
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import JobDetailBySlug

app_name = 'jobs'

router = DefaultRouter()
router.register(r'', views.JobViewSet, basename='job')

urlpatterns = [
    # specific endpoints first
    path('filter-options/', views.JobFilterOptionsView.as_view(), name='filter-options'),

    # include the viewset router (list/retrieve by id etc.)
    # Router-generated routes must come before the slug catch-all so that
    # explicit actions like /jobs/saved/ are matched correctly.
    path('', include(router.urls)),

    # slug-based job detail should come last so it doesn't shadow other
    # jobs-related endpoints (like filter-options/ or router actions).
    path('<slug:slug>/', JobDetailBySlug.as_view(), name='job-detail-by-slug'),
]
