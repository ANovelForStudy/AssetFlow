import type { Principal } from "~/lib/auth";
import { can, createPkce } from "~/lib/auth";

let refreshing: Promise<boolean> | undefined;

export function useSession() {
  const cache = useNuxtApp().$queryClient;
  const access = useState<string | null>("access", () => null);
  const user = useState<Principal | null>("principal", () => null);
  const loaded = useState("session-loaded", () => false);
  const csrf = useCookie<string>("af_csrf");
  async function csrfHeaders(): Promise<Record<string, string>> {
    if (!csrf.value) {
      const response = await $fetch<{ csrf_token: string }>(
        "/api/auth/session/csrf",
      );
      csrf.value = response.csrf_token;
    }
    return { "X-CSRF-Token": csrf.value };
  }
  async function exchange(body: Record<string, string>): Promise<void> {
    const result = await $fetch<{ access_token: string }>(
      "/api/auth/oauth/token",
      {
        method: "POST",
        headers: await csrfHeaders(),
        body: new URLSearchParams({ client_id: "assetflow-web", ...body }),
      },
    );
    access.value = result.access_token;
    user.value = await $fetch<Principal>("/api/auth/session/me", {
      headers: { Authorization: `Bearer ${access.value}` },
    });
    loaded.value = true;
  }
  async function restore(): Promise<boolean> {
    if (!refreshing)
      refreshing = (async () => {
        try {
          await exchange({ grant_type: "refresh_token" });
          return true;
        } catch {
          access.value = null;
          user.value = null;
          return false;
        } finally {
          loaded.value = true;
          refreshing = undefined;
        }
      })();
    return refreshing;
  }
  async function beginAuthorization(): Promise<void> {
    const pkce = await createPkce();
    sessionStorage.setItem("oauth-pkce", JSON.stringify(pkce));
    const query = new URLSearchParams({
      client_id: "assetflow-web",
      redirect_uri: `${location.origin}/callback`,
      response_type: "code",
      code_challenge_method: "S256",
      code_challenge: pkce.challenge,
      state: pkce.state,
    });
    location.assign(`/api/auth/oauth/authorize?${query}`);
  }
  async function login(email: string, password: string): Promise<void> {
    await $fetch("/api/auth/session/login", {
      method: "POST",
      headers: await csrfHeaders(),
      body: { email, password },
    });
    await beginAuthorization();
  }
  async function logout(): Promise<void> {
    await $fetch("/api/auth/session/logout", {
      method: "POST",
      headers: await csrfHeaders(),
    });
    access.value = null;
    user.value = null;
    cache.clear();
    await navigateTo("/login");
  }
  async function refreshPrincipal(): Promise<void> {
    if (!access.value) return;
    try {
      user.value = await $fetch<Principal>("/api/auth/session/me", {
        headers: { Authorization: `Bearer ${access.value}` },
      });
    } catch (error) {
      if ((error as { status?: number }).status === 401) await restore();
    }
  }
  return {
    access,
    user,
    loaded,
    restore,
    exchange,
    login,
    logout,
    refreshPrincipal,
    csrfHeaders,
    beginAuthorization,
    can: (permission: string) => can(user.value, permission),
  };
}
