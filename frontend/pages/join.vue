<script setup lang="ts">
definePageMeta({ layout: false });
const api = useApi();
const session = useSession();
const token = ref("");
const error = ref("");
const busy = ref(false);
onMounted(async () => {
  token.value =
    location.hash.slice(1) ||
    sessionStorage.getItem("workspace-invitation") ||
    "";
  if (token.value) sessionStorage.setItem("workspace-invitation", token.value);
  history.replaceState(null, "", "/join");
  if (!session.loaded.value) await session.restore();
});
async function accept(): Promise<void> {
  busy.value = true;
  error.value = "";
  try {
    const result = await api<{ workspace_id: string }>(
      "/api/assets/invitations/accept",
      { method: "POST", body: { token: token.value } },
    );
    sessionStorage.removeItem("workspace-invitation");
    await navigateTo(`/workspaces?workspace=${result.workspace_id}`);
  } catch {
    error.value =
      "This invitation is expired, revoked, already used, or you are already a member.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="grid min-h-screen place-items-center bg-[var(--background)] p-6">
    <section
      class="w-full max-w-lg space-y-5 rounded-2xl border bg-[var(--surface)] p-8"
    >
      <h1 class="text-2xl font-semibold">Join a workspace</h1>
      <p>Accept the invitation to access your team's shared collections.</p>
      <p v-if="error" role="alert" class="text-rose-600">{{ error }}</p>
      <p v-if="!token">Open the full invitation link your teammate sent you.</p>
      <template v-else-if="session.user.value"
        ><p class="text-sm text-slate-500">
          Joining as {{ session.user.value.username }}.
        </p>
        <button
          :disabled="busy"
          class="rounded-xl bg-indigo-600 px-5 py-3 text-white"
          @click="accept"
        >
          {{ busy ? "Joining…" : "Accept invitation" }}
        </button></template
      ><NuxtLink v-else to="/login" class="block text-indigo-500"
        >Sign in or create an account to continue →</NuxtLink
      ><NuxtLink to="/workspaces" class="block text-sm text-slate-500"
        >Back to workspaces</NuxtLink
      >
    </section>
  </main>
</template>
