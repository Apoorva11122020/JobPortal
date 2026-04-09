<script lang="ts">
  let token = ''; // set from load data if needed
  async function onSubmit(e: Event) {
    e.preventDefault();
    const form = e.currentTarget as HTMLFormElement;
    const fd = new FormData(form);
    for (const [k, v] of fd.entries()) console.log(k, ':', v);
    const res = await fetch(form.action || '/signup?/register', { method: 'POST', body: fd });
    console.log('server status', res.status, await res.text().catch(()=>null));
  }
</script>

<form method="post" action="/signup?/register" on:submit|preventDefault={onSubmit}>
  <input type="hidden" name="account_type" value="recruiter">
  <input type="hidden" name="token" value={token}>

  <input name="first_name" placeholder="First name" required>
  <input name="last_name" placeholder="Last name" required>
  <input name="email" type="email" placeholder="Email" required>
  <input name="phone" placeholder="Phone" required>
  <input name="job_title" placeholder="Job title" required>

  <input name="password" type="password" placeholder="Password" required>
  <input name="confirm_password" type="password" placeholder="Confirm Password" required>

  <input type="hidden" name="agree_to_terms" value="false">
  <label><input type="checkbox" name="agree_to_terms" value="true" required> I agree to Terms</label>

  <button type="submit">Create Account</button>
</form>