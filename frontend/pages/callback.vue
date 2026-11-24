<script setup lang="ts">
definePageMeta({ layout: false });
const error = ref("");
const route = useRoute();
const session = useSession();
onMounted(async () => {
  try {
    const saved = sessionStorage.getItem("oauth-pkce");
    sessionStorage.removeItem("oauth-pkce");
    const pkce = saved
      ? (JSON.parse(saved) as { state: string; verifier: string })
      : null;
    if (
      !pkce ||
      route.query.state !== pkce.state ||
      typeof route.query.code !== "string"
    )
      throw new Error("Invalid authorization response");
    await session.exchange({
      grant_type: "authorization_code",
      code: route.query.code,
      code_verifier: pkce.verifier,
      redirect_uri: `${location.origin}/callback`,
    });
    await navigateTo(
      sessionStorage.getItem("workspace-invitation") ? "/join" : "/assets",
      { replace: true },
    );
  } catch {
    error.value = "Sign-in could not be completed. Please try again.";
  }
});
</script>
<template>
  <main class="grid min-h-screen place-items-center">
    <div>
      <p>{{ error || "Completing secure sign-in…" }}</p>
      <NuxtLink v-if="error" to="/login">Back to sign in</NuxtLink>
    </div>
  </main>
</template>
