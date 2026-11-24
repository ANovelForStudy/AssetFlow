import { useQuery, useQueryClient } from "@tanstack/vue-query";
import type {
  Workspace,
  Collection,
  WorkspaceMember,
  Invitation,
  WorkspaceRole,
} from "~/lib/workspaces";
import { canManage } from "~/lib/workspaces";

export function useWorkspaces() {
  const api = useApi();
  const session = useSession();
  const cache = useQueryClient();
  const selected = ref("");
  const busy = ref(false);
  const failure = ref("");
  const invitationLink = ref("");
  const identity = computed(() => session.user.value?.id);
  const workspaces = useQuery({
    queryKey: ["workspaces", identity],
    queryFn: () => api<Workspace[]>("/api/assets/workspaces"),
    refetchInterval: 10_000,
  });
  const current = computed(() =>
    workspaces.data.value?.find((value) => value.id === selected.value),
  );
  const enabled = computed(() => Boolean(current.value));
  const collections = useQuery({
    queryKey: ["workspaces", identity, selected, "collections"],
    enabled,
    queryFn: () =>
      api<Collection[]>(`/api/assets/workspaces/${selected.value}/collections`),
    refetchInterval: 10_000,
  });
  const members = useQuery({
    queryKey: ["workspaces", identity, selected, "members"],
    enabled,
    queryFn: () =>
      api<WorkspaceMember[]>(
        `/api/assets/workspaces/${selected.value}/members`,
      ),
    refetchInterval: 10_000,
  });
  const invitations = useQuery({
    queryKey: ["workspaces", identity, selected, "invitations"],
    enabled: computed(() => canManage(current.value?.role)),
    queryFn: () =>
      api<Invitation[]>(`/api/assets/workspaces/${selected.value}/invitations`),
    refetchInterval: 10_000,
  });
  watch(selected, () => {
    invitationLink.value = "";
    failure.value = "";
  });
  watch(current, (value) => {
    if (!value || !canManage(value.role)) invitationLink.value = "";
  });
  async function perform(action: () => Promise<void>): Promise<void> {
    if (busy.value) return;
    busy.value = true;
    failure.value = "";
    try {
      await action();
      await cache.invalidateQueries({ queryKey: ["workspaces"] });
    } catch {
      failure.value =
        "Operation failed. Your access may have changed. Refresh and try again.";
    } finally {
      busy.value = false;
    }
  }
  async function createWorkspace(name: string): Promise<void> {
    await perform(async () => {
      const workspace = await api<Workspace>("/api/assets/workspaces", {
        method: "POST",
        body: { name },
      });
      selected.value = workspace.id;
    });
  }
  async function createCollection(name: string): Promise<void> {
    await perform(async () => {
      await api(`/api/assets/workspaces/${selected.value}/collections`, {
        method: "POST",
        body: { name },
      });
    });
  }
  async function assign(
    userId: string,
    role: WorkspaceRole | null,
  ): Promise<void> {
    await perform(async () => {
      await api(`/api/assets/workspaces/${selected.value}/members/${userId}`, {
        method: "PUT",
        body: { role },
      });
    });
  }
  async function invite(role: WorkspaceRole): Promise<void> {
    await perform(async () => {
      const result = await api<{ token: string }>(
        `/api/assets/workspaces/${selected.value}/invitations`,
        { method: "POST", body: { role } },
      );
      invitationLink.value = `${location.origin}/join#${result.token}`;
    });
  }
  async function revoke(id: string): Promise<void> {
    await perform(async () => {
      await api(`/api/assets/workspaces/${selected.value}/invitations/${id}`, {
        method: "DELETE",
      });
      invitationLink.value = "";
    });
  }
  return {
    selected,
    current,
    busy,
    failure,
    invitationLink,
    workspaces,
    collections,
    members,
    invitations,
    createWorkspace,
    createCollection,
    assign,
    invite,
    revoke,
  };
}
