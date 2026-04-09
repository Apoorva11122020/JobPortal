"""
Job Views for API v1
Provides job listing, detail, and filter options endpoints
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

# added imports to fix undefined names used below
from rest_framework.permissions import AllowAny
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from rest_framework import filters as drf_filters
from django_filters.rest_framework import DjangoFilterBackend

from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from django.db.models import Count, Q

from peeldb.models import JobPost, City, Skill, Industry, Qualification, SavedJobs, AppliedJobs
from .serializers import JobListSerializer, JobDetailSerializer
from .filters import JobFilter
from api.v1.profile.serializers import SavedJobSerializer


class JobPagination(PageNumberPagination):
    """Custom pagination for job listings"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class JobViewSet(viewsets.ModelViewSet):
    """
    ViewSet for job listings and details.

    Provides:
    - list: Paginated job listings with advanced filtering
    - retrieve: Detailed job information by ID or slug

    Filters available:
    - search: Search in title, company, description
    - location: Filter by city slugs (multiple)
    - skills: Filter by skill slugs (multiple)
    - industry: Filter by industry slugs (multiple)
    - education: Filter by qualification slugs (multiple)
    - job_type: Filter by job type (full-time, internship, etc.)
    - min_salary, max_salary: Salary range in LPA
    - min_experience, max_experience: Experience range in years
    - fresher: Fresher jobs only (boolean)
    - is_remote: Remote jobs only (boolean)
    - posted_after, posted_before: Date range filters

    Ordering:
    - published_on (default: newest first)
    - title
    - min_salary, max_salary
    """
    permission_classes = [AllowAny]
    pagination_class = JobPagination
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter, drf_filters.OrderingFilter]
    filterset_class = JobFilter
    search_fields = ['title', 'company_name', 'description', 'job_role']
    ordering_fields = ['published_on', 'title', 'min_salary', 'max_salary', 'created_on']
    ordering = ['-published_on']
    lookup_field = 'id'

    def get_queryset(self):
        """
        Get optimized queryset with prefetched relations
        Only returns Live jobs by default
        """
        return JobPost.objects.filter(
            status='Live'
        ).select_related(
            'company',
            'country',
            'major_skill'
        ).prefetch_related(
            'location',
            'skills',
            'industry',
            'edu_qualification'
        ).distinct()

    def get_serializer_class(self):
        """Use detailed serializer for retrieve, lightweight for list"""
        if self.action == 'retrieve':
            return JobDetailSerializer
        return JobListSerializer

    @extend_schema(
        summary="Get job details",
        description="Retrieve detailed information about a specific job by ID or slug",
        tags=['Jobs'],
    )
    def retrieve(self, request, *args, **kwargs):
        """
        Retrieve job by ID or slug
        Supports both numeric ID and string slug
        Normalizes slug to match database format (with leading/trailing slashes)
        """
        lookup_value = kwargs.get('id')

        # Log incoming lookup for debugging (helps diagnose 404s coming from slug mismatches)
        logger.debug('JobViewSet.retrieve called with lookup=%r', lookup_value)

        # Try to retrieve by ID first
        try:
            if lookup_value and str(lookup_value).isdigit():
                logger.debug('Attempting numeric ID lookup for id=%s', lookup_value)
                instance = self.get_queryset().get(id=int(lookup_value))
            else:
                # Normalize slug: ensure it starts and ends with /
                # Database slugs are stored as /slug-text/
                normalized_slug = (lookup_value or '').strip()
                logger.debug('Attempting slug lookup for raw=%r', lookup_value)
                if not normalized_slug.startswith('/'):
                    normalized_slug = '/' + normalized_slug
                if not normalized_slug.endswith('/'):
                    normalized_slug = normalized_slug + '/'
                logger.debug('Normalized slug=%r', normalized_slug)

                # Try exact raw slug first (some records may not have leading/trailing slashes)
                try:
                    instance = self.get_queryset().get(slug=lookup_value)
                except JobPost.DoesNotExist:
                    # try normalized slug
                    instance = self.get_queryset().get(slug=normalized_slug)
        except JobPost.DoesNotExist:
            logger.info('Job not found for lookup=%r (normalized=%r)', lookup_value, locals().get('normalized_slug'))
            return Response(
                {'detail': 'Job not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @extend_schema(
        summary="List jobs",
        description="Get paginated list of job postings with advanced filtering and search capabilities",
        parameters=[
            OpenApiParameter(
                name='search',
                type=OpenApiTypes.STR,
                description='Search in job title, company name, description, and job role',
                required=False,
            ),
            OpenApiParameter(
                name='location',
                type=OpenApiTypes.STR,
                description='Filter by location slug (can be specified multiple times)',
                required=False,
                many=True,
            ),
            OpenApiParameter(
                name='skills',
                type=OpenApiTypes.STR,
                description='Filter by skill slug (can be specified multiple times)',
                required=False,
                many=True,
            ),
            OpenApiParameter(
                name='industry',
                type=OpenApiTypes.STR,
                description='Filter by industry slug (can be specified multiple times)',
                required=False,
                many=True,
            ),
            OpenApiParameter(
                name='education',
                type=OpenApiTypes.STR,
                description='Filter by education/qualification slug (can be specified multiple times)',
                required=False,
                many=True,
            ),
            OpenApiParameter(
                name='job_type',
                type=OpenApiTypes.STR,
                description='Filter by job type (full-time, internship, walk-in, government, Fresher)',
                required=False,
                many=True,
            ),
            OpenApiParameter(
                name='min_salary',
                type=OpenApiTypes.NUMBER,
                description='Minimum salary in LPA (Lakhs Per Annum)',
                required=False,
            ),
            OpenApiParameter(
                name='max_salary',
                type=OpenApiTypes.NUMBER,
                description='Maximum salary in LPA (Lakhs Per Annum)',
                required=False,
            ),
            OpenApiParameter(
                name='min_experience',
                type=OpenApiTypes.INT,
                description='Minimum years of experience',
                required=False,
            ),
            OpenApiParameter(
                name='max_experience',
                type=OpenApiTypes.INT,
                description='Maximum years of experience',
                required=False,
            ),
            OpenApiParameter(
                name='fresher',
                type=OpenApiTypes.BOOL,
                description='Show only fresher jobs',
                required=False,
            ),
            OpenApiParameter(
                name='is_remote',
                type=OpenApiTypes.BOOL,
                description='Show only remote jobs',
                required=False,
            ),
            OpenApiParameter(
                name='ordering',
                type=OpenApiTypes.STR,
                description='Order results by field (prefix with - for descending). Options: published_on, title, min_salary, max_salary',
                required=False,
            ),
            OpenApiParameter(
                name='page',
                type=OpenApiTypes.INT,
                description='Page number for pagination',
                required=False,
            ),
            OpenApiParameter(
                name='page_size',
                type=OpenApiTypes.INT,
                description='Number of results per page (max 100)',
                required=False,
            ),
        ],
        tags=['Jobs'],
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary="Manage saved jobs",
        description="Save, unsave, or get saved jobs (requires authentication)",
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'job_id': {
                        'type': 'integer',
                        'description': 'ID of the job to save (required for POST)'
                    }
                }
            }
        },
        responses={
            200: {'description': 'Success - GET returns list of saved jobs'},
            201: {'description': 'Job saved successfully'},
            400: {'description': 'Bad request'},
            404: {'description': 'Job not found'}
        },
        tags=['Jobs'],
    )
    @action(detail=False, methods=['get', 'post'], permission_classes=[IsAuthenticated], url_path='saved')
    def saved(self, request):
        """
        GET: return the authenticated user's saved jobs (as job list objects)
        POST: create (save/bookmark) a job for the authenticated user.
        POST body: {"job": <job_id>} or {"job_id": <job_id>}
        """
        # Handle GET: return list of JobPost objects that the user has saved
        if request.method == 'GET':
            saved_qs = SavedJobs.objects.filter(user=request.user).select_related('job_post')
            job_posts = [s.job_post for s in saved_qs]
            serializer = JobListSerializer(job_posts, many=True, context={'request': request})
            return Response(serializer.data)

        # POST: create/save
        job_id = request.data.get('job') or request.data.get('job_id')
        if not job_id:
            return Response({'detail': 'job id required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            job = JobPost.objects.get(pk=job_id)
        except JobPost.DoesNotExist:
            return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

        # SavedJobs model references the job via `job_post` field
        saved, created = SavedJobs.objects.get_or_create(user=request.user, job_post=job)
        serializer = SavedJobSerializer(saved, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['delete'], permission_classes=[IsAuthenticated], url_path='saved')
    def unsave(self, request, pk=None):
        """
        Unsave (remove bookmark) for the given job id.
        DELETE /api/v1/jobs/<id>/saved/
        """
        try:
            job = JobPost.objects.get(pk=pk)
        except JobPost.DoesNotExist:
            return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

        # Filter by job_post field on the SavedJobs model
        deleted, _ = SavedJobs.objects.filter(user=request.user, job_post=job).delete()
        if deleted:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({'detail': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated], url_path='saved')
    def save_detail(self, request, id=None, pk=None, **kwargs):
        """
        Save (bookmark) a job by its detail URL.
        POST /api/v1/jobs/<id>/saved/
        This mirrors the detail=False `saved` action but is convenient for clients that POST to the job URL.
        """
        lookup_id = id or pk
        try:
            job = JobPost.objects.get(pk=lookup_id)
        except JobPost.DoesNotExist:
            return Response({'detail': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        # SavedJobs points to the job via `job_post`
        saved, created = SavedJobs.objects.get_or_create(user=request.user, job_post=job)
        serializer = SavedJobSerializer(saved, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated], url_path='save')
    def save_alias(self, request, id=None, pk=None, **kwargs):
        """
        Alias endpoint to support POST /api/v1/jobs/<id>/save/ used by some clients.
        Behaves the same as `save_detail`.
        """
        return self.save_detail(request, id=id, pk=pk, **kwargs)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated], url_path='applications')
    def applications(self, request):
        """
        Return the authenticated user's applications with job details and application metadata.
        """
        applied_qs = AppliedJobs.objects.filter(user=request.user).select_related('job_post')
        jobs = []
        for app in applied_qs:
            job_ser = JobListSerializer(app.job_post, context={'request': request}).data
            # attach application metadata
            job_ser.update({
                'application_id': app.id,
                'application_status': app.status,
                'applied_on': app.created_on if hasattr(app, 'created_on') else None,
                'remarks': app.remarks if hasattr(app, 'remarks') else None,
            })
            jobs.append(job_ser)

        return Response(jobs)

    @extend_schema(
        summary="Apply for job",
        description="Submit an application for a job (requires authentication)",
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'remarks': {
                        'type': 'string',
                        'description': 'Optional remarks or cover letter',
                        'nullable': True
                    }
                }
            }
        },
        responses={
            201: {
                'type': 'object',
                'properties': {
                    'message': {'type': 'string'},
                    'application_id': {'type': 'integer'}
                }
            },
            400: {'description': 'Already applied or invalid request'},
            404: {'description': 'Job not found'}
        },
        tags=['Jobs'],
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated], url_path='apply')
    def apply_for_job(self, request, id=None):
        """Apply for a job"""
        try:
            job = JobPost.objects.get(id=id, status='Live')
        except JobPost.DoesNotExist:
            return Response(
                {'error': 'Job not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Check if job can still accept applications (30-day rule)
        if not job.can_accept_applications():
            return Response(
                {'error': 'This job is no longer accepting applications'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if already applied
        if AppliedJobs.objects.filter(job_post=job, user=request.user).exists():
            return Response(
                {'error': 'You have already applied for this job'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get request metadata
        ip_address = request.META.get('REMOTE_ADDR', '')
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        remarks = request.data.get('remarks', '')

        # Create application - use 'Pending' so recruiter pipeline and actions
        # treat new applications consistently (Pending/Shortlisted/Hired/Rejected)
        application = AppliedJobs.objects.create(
            job_post=job,
            user=request.user,
            status='Pending',
            remarks=remarks,
            ip_address=ip_address,
            user_agent=user_agent
        )

        return Response(
            {
                'message': 'Application submitted successfully',
                'application_id': application.id
            },
            status=status.HTTP_201_CREATED
        )


class JobFilterOptionsView(APIView):
    """
    API endpoint to get available filter options with job counts.

    Returns all available locations, skills, industries, and education
    options along with the count of live jobs for each option.

    This endpoint is useful for populating filter dropdowns/checkboxes
    with real-time counts.
    """
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Get filter options",
        description="Retrieve all available filter options (locations, skills, industries, education) with job counts",
        responses={
            200: {
                "type": "object",
                "properties": {
                    "locations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "name": {"type": "string"},
                                "slug": {"type": "string"},
                                "count": {"type": "integer"}
                            }
                        }
                    },
                    "skills": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer"},
                                "name": {"type": "string"},
                                "slug": {"type": "string"},
                                "count": {"type": "integer"}
                            }
                        }
                    },
                    "industries": {"type": "array"},
                    "education": {"type": "array"},
                    "job_types": {"type": "array"},
                }
            }
        },
        tags=['Jobs'],
    )
    def get(self, request):
        """Get all filter options with job counts"""

        # Base queryset for live jobs
        live_jobs = JobPost.objects.filter(status='Live')

        # Get locations with job counts
        locations = City.objects.filter(
            locations__in=live_jobs
        ).annotate(
            count=Count('locations', filter=Q(locations__status='Live'))
        ).order_by('-count', 'name').values('id', 'name', 'slug', 'count')[:50]

        # Get skills with job counts
        skills = Skill.objects.filter(
            jobpost__in=live_jobs
        ).annotate(
            count=Count('jobpost', filter=Q(jobpost__status='Live'))
        ).order_by('-count', 'name').values('id', 'name', 'slug', 'count')[:50]

        # Get industries with job counts
        industries = Industry.objects.filter(
            jobpost__in=live_jobs
        ).annotate(
            count=Count('jobpost', filter=Q(jobpost__status='Live'))
        ).order_by('-count', 'name').values('id', 'name', 'slug', 'count')

        # Get education/qualifications with job counts
        education = Qualification.objects.filter(
            jobpost__in=live_jobs
        ).annotate(
            count=Count('jobpost', filter=Q(jobpost__status='Live'))
        ).order_by('-count', 'name').values('id', 'name', 'slug', 'count')

        # Get job types with counts
        from peeldb.models import JOB_TYPE
        job_types = []
        for value, label in JOB_TYPE:
            count = live_jobs.filter(job_type=value).count()
            if count > 0:
                job_types.append({
                    'value': value,
                    'label': label,
                    'count': count
                })

        return Response({
            'locations': list(locations),
            'skills': list(skills),
            'industries': list(industries),
            'education': list(education),
            'job_types': job_types,
        })


from rest_framework.generics import RetrieveAPIView
from django.http import Http404
from peeldb.models import JobPost
from .serializers import JobDetailSerializer
import logging
from rest_framework.response import Response as DRFResponse
from rest_framework import status as drf_status

logger = logging.getLogger(__name__)

class JobDetailBySlug(RetrieveAPIView):
    """
    Retrieve a job by its slug field (tries raw slug, then normalized slug)
    URL: /api/v1/jobs/<slug:slug>/
    """
    queryset = JobPost.objects.filter(status='Live')
    serializer_class = JobDetailSerializer
    lookup_field = "slug"

    def get_object(self):
        lookup = self.kwargs.get("slug")
        qs = self.get_queryset()
        # try exact match
        try:
            return qs.get(slug=lookup)
        except JobPost.DoesNotExist:
            # try normalized slug with leading/trailing slashes if stored that way
            normalized = lookup.strip()
            if not normalized.startswith("/"):
                normalized = "/" + normalized
            if not normalized.endswith("/"):
                normalized = normalized + "/"
            try:
                return qs.get(slug=normalized)
            except JobPost.DoesNotExist:
                raise Http404("Job not found")

    def get(self, request, *args, **kwargs):
        """Override to add explicit error handling and logging for debugging."""
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            # Let DRF handle 404 normally
            raise
        except Exception as exc:
            # Log the full traceback for server-side debugging and return a clear JSON response
            logger.exception("Error in JobDetailBySlug.get: %s", exc)
            return DRFResponse({"message": "Failed to load job details", "detail": str(exc)}, status=drf_status.HTTP_500_INTERNAL_SERVER_ERROR)
