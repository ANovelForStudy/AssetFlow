import type { WorkspaceRole } from "~/lib/workspaces";

export const activityActions = {
  "asset.uploaded": "Uploaded asset",
  "asset.trashed": "Moved asset to trash",
  "asset.restored": "Restored asset",
  "asset.purged": "Permanently deleted asset",
  "invitation.created": "Created invitation",
  "invitation.accepted": "Accepted invitation",
  "member.role_changed": "Changed member role",
  "member.removed": "Removed member",
} as const;

export type ActivityAction = keyof typeof activityActions;

export interface ActivityEntry {
  id: string;
  occurred_at: string;
  actor_id: string;
  actor_name: string;
  action: ActivityAction;
  resource_id: string;
  resource_label: string | null;
  previous_role: WorkspaceRole | null;
  new_role: WorkspaceRole | null;
}

export interface ActivityPage {
  entries: ActivityEntry[];
  next_cursor: string | null;
}

export function canReadActivity(role?: WorkspaceRole): boolean {
  return role === "owner" || role === "admin";
}

export function activityPath(
  workspace: string,
  filters: { actor: string; action: string; cursor?: string },
): string {
  const params = new URLSearchParams({ limit: "25" });
  if (filters.actor) params.set("actor_id", filters.actor);
  if (filters.action) params.set("action", filters.action);
  if (filters.cursor) params.set("before", filters.cursor);
  return `/api/assets/workspaces/${workspace}/activity?${params}`;
}
