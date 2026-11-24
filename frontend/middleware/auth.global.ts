export default defineNuxtRouteMiddleware(async (to) => {
  const path = to.path.replace(/\/+$/, "") || "/";
  if (["/login", "/callback", "/join"].includes(path)) return;
  const session = useSession();
  if (!session.loaded.value) await session.restore();
  if (!session.user.value) return navigateTo("/login");
  if (
    path === "/settings" &&
    !session.can("roles:read") &&
    !session.can("users:read")
  )
    return navigateTo("/assets");
});
