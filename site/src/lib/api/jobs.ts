/**
 * Jobs API Client
 * Functions for interacting with the jobs API endpoints
 */

import { apiClient } from './client';
import { getApiBasePath } from '$lib/config/env';
import type {
  Job,
  JobDetail,
  JobListResponse,
  JobFilterOptions,
  JobSearchParams,
} from '$lib/types/jobs';

/**
 * Jobs API namespace
 */
export const jobsApi = {
  /**
   * Fetch paginated job listings with filters
   * @param params - Search and filter parameters
   * @returns Paginated job list response
   */
  async list(params: JobSearchParams = {}): Promise<JobListResponse> {
    const queryParams = new URLSearchParams();

    // Add pagination params
    if (params.page) queryParams.set('page', params.page.toString());
    if (params.page_size) queryParams.set('page_size', params.page_size.toString());

    // Add search param
    if (params.search) queryParams.set('search', params.search);

    // Add filter params (arrays)
    if (params.location?.length) {
      params.location.forEach((loc) => queryParams.append('location', loc));
    }
    if (params.skills?.length) {
      params.skills.forEach((skill) => queryParams.append('skills', skill));
    }
    if (params.industry?.length) {
      params.industry.forEach((ind) => queryParams.append('industry', ind));
    }
    if (params.education?.length) {
      params.education.forEach((edu) => queryParams.append('education', edu));
    }
    if (params.job_type?.length) {
      params.job_type.forEach((type) => queryParams.append('job_type', type));
    }

    // Add numeric filters
    if (params.min_salary !== undefined && params.min_salary !== null) {
      queryParams.set('min_salary', params.min_salary.toString());
    }
    if (params.max_salary !== undefined && params.max_salary !== null) {
      queryParams.set('max_salary', params.max_salary.toString());
    }
    if (params.min_experience !== undefined && params.min_experience !== null) {
      queryParams.set('min_experience', params.min_experience.toString());
    }
    if (params.max_experience !== undefined && params.max_experience !== null) {
      queryParams.set('max_experience', params.max_experience.toString());
    }

    // Add boolean filters
    if (params.fresher !== undefined) {
      queryParams.set('fresher', params.fresher.toString());
    }
    if (params.is_remote !== undefined) {
      queryParams.set('is_remote', params.is_remote.toString());
    }

    // Add date filters
    if (params.posted_after) {
      queryParams.set('posted_after', params.posted_after);
    }
    if (params.posted_before) {
      queryParams.set('posted_before', params.posted_before);
    }

    // Add ordering
    if (params.ordering) {
      queryParams.set('ordering', params.ordering);
    }

    const queryString = queryParams.toString();
    const url = queryString ? `/jobs/?${queryString}` : '/jobs/';

    // Don't skip auth - we need it to check if jobs are saved
    const response = await apiClient.get<JobListResponse>(url, false);
    return response;
  },

  /**
   * Fetch single job details by ID or slug
   * @param idOrSlug - Job ID (number) or slug (string)
   * @returns Detailed job information
   */
  async get(idOrSlug: string | number): Promise<JobDetail> {
    // Try detail endpoint first (may 404 if backend expects different lookup)
    try {
      const response = await apiClient.get<JobDetail>(`/jobs/${idOrSlug}/`, false);
      return response;
    } catch (err: any) {
      // If detail endpoint returned 404 and we were given a slug, try list-by-slug fallback
      const msg = String(err?.message ?? '');
      if ((typeof idOrSlug === 'string') && (msg.includes('404') || msg.toLowerCase().includes('not found'))) {
        // use the list filter to find by slug and return first result
        const slug = encodeURIComponent(idOrSlug);
        const list = await apiClient.get<JobListResponse>(`/jobs/?slug=${slug}`, false);
        const job = list.results && list.results[0];
        if (!job) throw new Error('Job not found.');
        // If the list response doesn't include full detail fields, optionally fetch detail by id
        if (!('description' in job) && job.id) {
          return await apiClient.get<JobDetail>(`/jobs/${job.id}/`, false);
        }
        return job as unknown as JobDetail;
      }
      throw err;
    }
  },

  /**
   * Fetch all available filter options with job counts
   * @returns Filter options with counts
   */
  async getFilterOptions(): Promise<JobFilterOptions> {
    const response = await apiClient.get<JobFilterOptions>('/jobs/filter-options/', true);
    return response;
  },

  /**
   * Save/bookmark a job (requires authentication)
   * Tries multiple endpoints and methods until one succeeds.
   * @param jobId - Job ID to save
   */
  async save(jobId: number): Promise<void> {
    const candidates = [
      { method: 'POST', url: `/profile/saved-jobs/`, body: { job: jobId } },
      { method: 'POST', url: `/jobs/saved/`, body: { job_id: jobId } },
      { method: 'POST', url: `/jobs/${jobId}/saved/`, body: {} },
      { method: 'POST', url: `/jobs/${jobId}/save/`, body: {} },
      { method: 'PUT', url: `/jobs/${jobId}/saved/`, body: {} },
    ];

    let lastError: any = null;
    for (const c of candidates) {
      try {
        // probe endpoint first to see allowed methods (prevents blind POST that returns 405)
        const allowed = await probeAllowedMethods(c.url);
        const prefers = allowed.length ? allowed : [c.method];

        // choose a method that both the probe allows and our candidate suggests
        let methodToUse: string | null = null;
        for (const m of prefers) {
          if (m === c.method || ['POST','PUT','DELETE'].includes(m)) {
            methodToUse = m;
            break;
          }
        }
        if (!methodToUse) {
          // if probe returned no useful info, fall back to candidate method
          methodToUse = c.method;
        }

        if (methodToUse === 'POST') {
          await apiClient.post(c.url, c.body);
        } else if (methodToUse === 'PUT') {
          await apiClient.put(c.url, c.body);
        } else if (methodToUse === 'DELETE') {
          await apiClient.delete(c.url);
        } else {
          // last-resort try POST
          await apiClient.post(c.url, c.body);
        }

        return; // success
      } catch (err: any) {
        lastError = err;
        const msg = String(err?.message ?? err);
        if (msg.includes('401') || msg.includes('Given token not valid') || msg.includes('403')) {
          // surface auth errors immediately
          throw err;
        }
        // otherwise continue to next candidate
      }
    }

    throw lastError ?? new Error('Failed to save job');
  },

  /**
   * Unsave/unbookmark a job (requires authentication)
   * @param jobId - Job ID to unsave
   */
  async unsave(jobId: number): Promise<void> {
    await apiClient.delete(`/jobs/${jobId}/saved/`);
  },

  /**
   * Get user's saved jobs (requires authentication)
   * @returns List of saved jobs
   */
  async getSaved(): Promise<Job[]> {
    const response = await apiClient.get<Job[]>('/jobs/saved/');
    return response;
  },

  /**
   * Get user's applications (requires authentication)
   */
  async getApplications(): Promise<Job[]> {
    const response = await apiClient.get<Job[]>('/jobs/applications/');
    return response;
  },

  /**
   * Apply for a job (requires authentication)
   * @param jobId - Job ID to apply for
   * @param remarks - Optional cover letter or remarks
   */
  async apply(jobId: number, remarks?: string): Promise<{ message: string; application_id: number }> {
    const response = await apiClient.post<{ message: string; application_id: number }>(
      `/jobs/${jobId}/apply/`,
      remarks ? { remarks } : {}
    );
    return response;
  },
};

/**
 * Backwards-compatible helper that tries profile endpoint then fallbacks.
 */
export async function saveJob(jobId: number) {
  // prefer the jobsApi.save which already probes endpoints
  return jobsApi.save(jobId);
}

// helper: probe endpoint for allowed methods using OPTIONS
async function probeAllowedMethods(path: string): Promise<string[]> {
  try {
    const url = `${getApiBasePath()}${path}`;
    const res = await fetch(url, { method: 'OPTIONS', credentials: 'include' });
    if (!res.ok) return [];
    const allow = res.headers.get('allow') || res.headers.get('Allow') || '';
    return allow.split(',').map((s) => s.trim().toUpperCase()).filter(Boolean);
  } catch {
    return [];
  }
}
