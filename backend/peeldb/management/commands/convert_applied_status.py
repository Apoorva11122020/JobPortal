from django.core.management.base import BaseCommand, CommandError

class Command(BaseCommand):
    help = "Convert AppliedJobs rows with status 'Applied' to 'Pending' (optionally filtered by job or recruiter)"

    def add_arguments(self, parser):
        parser.add_argument('--job-id', type=int, help='Only convert applications for this job id')
        parser.add_argument('--recruiter-email', type=str, help='Only convert applications for jobs owned by recruiter with this email')
        parser.add_argument('--dry-run', action='store_true', help='Show counts but do not perform update')

    def handle(self, *args, **options):
        from peeldb.models import AppliedJobs

        job_id = options.get('job_id')
        recruiter_email = options.get('recruiter_email')
        dry_run = options.get('dry_run')

        qs = AppliedJobs.objects.filter(status='Applied')

        if job_id:
            qs = qs.filter(job_post__id=job_id)

        if recruiter_email:
            qs = qs.filter(job_post__user__email__icontains=recruiter_email)

        total = qs.count()
        self.stdout.write(f'Found {total} application(s) with status="Applied" matching filters')

        if total == 0:
            return

        if dry_run:
            self.stdout.write('Dry run: no changes made')
            return

        updated = qs.update(status='Pending')
        self.stdout.write(self.style.SUCCESS(f'Updated {updated} row(s) to status="Pending"'))
