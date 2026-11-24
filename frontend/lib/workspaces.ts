export type WorkspaceRole = "owner" | "admin" | "editor" | "viewer";
export interface Workspace {
  id: string;
  name: string;
  role: WorkspaceRole;
}
export interface Collection {
  id: string;
  workspace_id: string;
  name: string;
}
export interface WorkspaceMember {
  user_id: string;
  display_name: string;
  role: WorkspaceRole;
}
export interface Invitation {
  id: string;
  role: WorkspaceRole;
  expires_at: string;
  consumed: boolean;
}

export function canEdit(role?: WorkspaceRole): boolean {
  return role === "owner" || role === "admin" || role === "editor";
}
export function canManage(role?: WorkspaceRole): boolean {
  return role === "owner" || role === "admin";
}
export function canAssign(
  actor: WorkspaceRole,
  target: WorkspaceRole,
): boolean {
  return (
    canManage(actor) &&
    target !== "owner" &&
    (actor === "owner" || target !== "admin")
  );
}
