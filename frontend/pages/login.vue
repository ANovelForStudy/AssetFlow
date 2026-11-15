<script setup lang="ts">
definePageMeta({ layout: false });
const session = useSession();
const { data: providers } = await useFetch<string[]>("/api/auth/providers");
onMounted(async () => {
  if (useRoute().query.external === "complete")
    await session.beginAuthorization();
});
const registering = ref(false);
const email = ref("");
const password = ref("");
const username = ref("");
const busy = ref(false);
const error = ref("");
async function submit(): Promise<void> {
  busy.value = true;
  error.value = "";
  try {
    if (registering.value)
      await $fetch("/api/auth/session/register", {
        method: "POST",
        headers: await session.csrfHeaders(),
        body: {
          email: email.value,
          username: username.value,
          password: password.value,
        },
      });
    await session.login(email.value, password.value);
  } catch {
    error.value = registering.value
      ? "Registration failed. Check your details or try another email and username."
      : "Unable to sign in. Check your credentials and try again.";
    busy.value = false;
  }
}
</script>
<template>
  <main class="grid min-h-screen bg-[#f5f6fa] text-slate-900 lg:grid-cols-2">
    <section
      class="hidden flex-col justify-between bg-[#15182c] p-14 text-white lg:flex"
    >
      <div class="text-xl font-semibold tracking-tight">◈ AssetFlow</div>
      <div>
        <p class="mb-5 text-xs uppercase tracking-[.25em] text-indigo-300">
          A home for your digital work
        </p>
        <h1 class="max-w-lg text-6xl font-medium leading-tight tracking-tight">
          Less searching.<br />More creating.
        </h1>
        <p class="mt-7 max-w-md leading-relaxed text-slate-400">
          Keep your team's images and documents organized, processed, and ready
          for the next idea.
        </p>
      </div>
      <p class="text-xs text-slate-500">
        PRIVATE WORKSPACES · AUTOMATIC PREVIEWS · CONTROLLED ACCESS
      </p>
    </section>
    <section class="grid place-items-center p-7">
      <div class="w-full max-w-sm">
        <div class="mb-10 text-xl font-semibold lg:hidden">◈ AssetFlow</div>
        <p
          class="text-xs font-semibold uppercase tracking-widest text-indigo-600"
        >
          Your workspace awaits
        </p>
        <h2 class="mt-3 text-3xl font-semibold tracking-tight">
          {{ registering ? "Create an account" : "Welcome back" }}
        </h2>
        <p class="mt-3 text-sm text-slate-500">
          {{
            registering
              ? "A clear space for every asset."
              : "Sign in to your asset library."
          }}
        </p>
        <form class="mt-8 space-y-5" @submit.prevent="submit">
          <label v-if="registering" class="block text-sm font-medium"
            >Username<input
              v-model="username"
              required
              pattern="[a-z][a-z0-9_]{2,31}"
              autocomplete="username"
              class="mt-2 w-full rounded-xl border bg-white px-4 py-3"
          /></label>
          <label class="block text-sm font-medium"
            >Email address<input
              v-model="email"
              required
              type="email"
              autocomplete="email"
              class="mt-2 w-full rounded-xl border bg-white px-4 py-3"
          /></label>
          <label class="block text-sm font-medium"
            >Password<input
              v-model="password"
              required
              type="password"
              :minlength="registering ? 12 : 1"
              maxlength="128"
              :autocomplete="registering ? 'new-password' : 'current-password'"
              class="mt-2 w-full rounded-xl border bg-white px-4 py-3"
            /><span v-if="registering" class="mt-2 block text-xs text-slate-400"
              >At least 12 characters</span
            ></label
          >
          <p
            v-if="error"
            role="alert"
            class="rounded-lg bg-rose-50 p-3 text-sm text-rose-700"
          >
            {{ error }}
          </p>
          <button
            :disabled="busy"
            class="w-full rounded-xl bg-indigo-600 py-3 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:opacity-50"
          >
            {{
              busy
                ? "Please wait…"
                : registering
                  ? "Create workspace account"
                  : "Sign in"
            }}
          </button>
        </form>
        <div class="mt-5 grid gap-3">
          <template v-for="provider in ['github', 'google']" :key="provider">
            <a
              v-if="providers?.includes(provider)"
              :key="provider"
              :href="`/api/auth/providers/${provider}/start`"
              class="rounded-xl border bg-white py-3 text-center text-sm font-medium"
              >Continue with
              {{ provider === "github" ? "GitHub" : "Google" }}</a
            >
            <button
              v-else
              disabled
              class="rounded-xl border bg-slate-100 py-3 text-center text-sm text-slate-500"
              :aria-label="`${provider} sign-in is not configured`"
            >
              {{ provider === "github" ? "GitHub" : "Google" }} · Not configured
            </button>
          </template>
        </div>
        <button
          class="mt-6 w-full text-sm text-slate-500 hover:text-indigo-600"
          @click="
            registering = !registering;
            error = '';
          "
        >
          {{
            registering
              ? "Already have an account? Sign in"
              : "New here? Create an account"
          }}
        </button>
      </div>
    </section>
  </main>
</template>
