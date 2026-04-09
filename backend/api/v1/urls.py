"""
API v1 URL routing
"""
from django.urls import path, include
from .jobs.views import JobDetailBySlug

app_name = "v1"

# Register specific sub-app includes first so their explicit routes are matched
# before more generic/catch-all slug patterns. This prevents paths like
# /api/v1/jobs/filter-options/ from being captured by the slug view.
urlpatterns = [
    path("auth/", include("api.v1.auth.urls")),
    path("profile/", include("api.v1.profile.urls")),
    path("locations/", include("api.v1.locations.urls")),
    path("skills/", include("api.v1.skills.urls")),
    path("employment/", include("api.v1.employment.urls")),
    path("companies/", include("api.v1.companies.urls")),
    path("contact/", include("api.v1.contact.urls")),
    path("recruiter/", include("api.v1.recruiter.urls")),

    path("jobs/", include("api.v1.jobs.urls")),
]
