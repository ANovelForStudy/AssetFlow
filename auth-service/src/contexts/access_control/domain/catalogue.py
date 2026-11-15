"""Permissions supported by AssetFlow and initial system roles."""

PERMISSIONS = frozenset({
    "assets:read",
    "assets:upload",
    "assets:delete",
    "assets:manage",
    "users:read",
    "users:manage",
    "roles:read",
    "roles:manage",
})
SYSTEM_ROLES = {
    "viewer": frozenset({"assets:read"}),
    "member": frozenset({"assets:read", "assets:upload", "assets:delete"}),
    "admin": PERMISSIONS,
}
