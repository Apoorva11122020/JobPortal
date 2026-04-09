import { redirect } from '@sveltejs/kit';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ url }) => {
	// Preserve any query params (e.g., ?redirect=/dashboard/jobs/new/)
	const qs = url.search ? url.search : '';

	// Permanently forward to the auth login route which contains the actual UI/logic
	throw redirect(307, `/auth/login/${qs}`);
};
