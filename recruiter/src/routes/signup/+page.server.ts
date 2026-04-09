import { redirect } from '@sveltejs/kit';
import type { Actions } from './$types';

export function load() {
  throw redirect(307, '/auth/signup'); // adjust new path if different
}

export const actions: Actions = {
  default: async ({ request }) => {
    const form = await request.formData();
    for (const [k, v] of form.entries()) console.log('INCOMING:', k, v);
    // keep existing validation / create account logic here
    return { success: false }; // placeholder
  }
};