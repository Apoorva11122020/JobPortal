import { env } from '$env/dynamic/public';
import type { HandleClientError } from '@sveltejs/kit';

/**
 * SvelteKit Client Hooks
 * Handles client-side initialization and error handling
 */

const apiBase = env.PUBLIC_API_BASE_URL ?? 'http://localhost:3000';

export const handleError: HandleClientError = ({ error, event }) => {
    console.error('Client error:', error, 'Event:', event);

    return {
        message: 'An unexpected error occurred. Please try again.',
        code: 'UNKNOWN'
    };
};
