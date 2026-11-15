<script setup lang="ts">
import { useQuery, useQueryClient } from "@tanstack/vue-query";
interface Role {
  name: string;
  permissions: string[];
  system: boolean;
}
interface User {
  id: string;
  username: string;
  email: string;
  roles: string[];
}
const api = useApi();
const session = useSession();
const cache = useQueryClient();
const { data: roles } = useQuery({
  queryKey: ["roles", computed(() => session.user.value?.id)],
  queryFn: () => api<Role[]>("/api/auth/roles"),
  enabled: computed(() => session.can("roles:read")),
});
const { data: users } = useQuery({
  queryKey: ["users", computed(() => session.user.value?.id)],
  queryFn: () => api<User[]>("/api/auth/users"),
  enabled: computed(() => session.can("users:read")),
});
const name = ref("");
const permissions = ref<string[]>([]);
const error = ref("");
const saving = ref(false);
const catalogue = [
  "assets:read",
  "assets:upload",
  "assets:delete",
  "assets:manage",
  "users:read",
  "users:manage",
  "roles:read",
  "roles:manage",
];
async function saveRole(): Promise<void> {
  saving.value = true;
  error.value = "";
  try {
    await api(`/api/auth/roles/${encodeURIComponent(name.value)}`, {
      method: "PUT",
      body: { permissions: permissions.value },
    });
    await cache.invalidateQueries({ queryKey: ["roles"] });
    name.value = "";
    permissions.value = [];
  } catch {
    error.value = "Unable to save role. System roles are protected.";
  } finally {
    saving.value = false;
  }
}
async function assign(
  user: User,
  role: string,
  selected: boolean,
): Promise<void> {
  error.value = "";
  const next = selected
    ? [...user.roles, role]
    : user.roles.filter((value) => value !== role);
  try {
    await api(`/api/auth/users/${user.id}/roles`, {
      method: "PUT",
      body: { roles: next },
    });
    await cache.invalidateQueries({ queryKey: ["users"] });
  } catch {
    error.value =
      "Assignment rejected. You cannot change your own roles or remove the last administrator.";
  }
}
</script>
<template>
  <section class="p-6 lg:p-10">
    <p class="text-xs uppercase tracking-widest text-indigo-500">
      Workspace administration
    </p>
    <h1 class="mt-3 text-3xl font-semibold">Access control</h1>
    <p class="mt-3 text-sm text-slate-400">
      Grant precise capabilities through reusable roles.
    </p>
    <p
      v-if="error"
      role="alert"
      class="mt-6 rounded-xl bg-rose-50 p-4 text-sm text-rose-700"
    >
      {{ error }}
    </p>
    <div class="mt-8 grid gap-8 xl:grid-cols-2">
      <div v-if="session.can('roles:read')">
        <h2 class="mb-4 font-medium">Roles</h2>
        <div
          v-for="role in roles"
          :key="role.name"
          class="mb-3 rounded-xl border p-5"
        >
          <div class="flex justify-between">
            <h3 class="font-medium">{{ role.name }}</h3>
            <span v-if="role.system" class="text-xs text-slate-400"
              >System role</span
            ><button
              v-else-if="session.can('roles:manage')"
              class="text-xs text-indigo-600"
              @click="
                name = role.name;
                permissions = [...role.permissions];
              "
            >
              Edit
            </button>
          </div>
          <div class="mt-3 flex flex-wrap gap-2">
            <span
              v-for="permission in role.permissions"
              :key="permission"
              class="rounded-md bg-indigo-50 px-2 py-1 text-xs text-indigo-700"
              >{{ permission }}</span
            >
          </div>
        </div>
        <form
          v-if="session.can('roles:manage')"
          class="mt-6 rounded-xl border p-5"
          @submit.prevent="saveRole"
        >
          <h3 class="mb-4 font-medium">Create or update custom role</h3>
          <input
            v-model="name"
            required
            pattern="[a-z][a-z0-9_-]{2,62}"
            placeholder="Role name"
            class="w-full rounded-lg border bg-transparent p-3 text-sm"
          />
          <div class="my-5 grid gap-3 sm:grid-cols-2">
            <label
              v-for="permission in catalogue"
              :key="permission"
              class="flex items-center gap-2 text-xs"
              ><input
                v-model="permissions"
                type="checkbox"
                :value="permission"
              />{{ permission }}</label
            >
          </div>
          <button
            :disabled="saving"
            class="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white"
          >
            Save role
          </button>
        </form>
      </div>
      <div v-if="session.can('users:read')">
        <h2 class="mb-4 font-medium">People</h2>
        <div
          v-for="user in users"
          :key="user.id"
          class="mb-3 rounded-xl border p-5"
        >
          <h3 class="font-medium">{{ user.username }}</h3>
          <p class="mt-1 text-xs text-slate-400">{{ user.email }}</p>
          <p class="mt-2 text-xs text-slate-500">
            {{ user.roles.join(" · ") || "No roles assigned" }}
          </p>
          <div class="mt-4 flex flex-wrap gap-4">
            <label
              v-for="role in roles"
              :key="role.name"
              class="flex items-center gap-2 text-xs"
              ><input
                type="checkbox"
                :checked="user.roles.includes(role.name)"
                :disabled="
                  !session.can('users:manage') ||
                  user.id === session.user.value?.id
                "
                @change="
                  assign(
                    user,
                    role.name,
                    ($event.target as HTMLInputElement).checked,
                  )
                "
              />{{ role.name }}</label
            >
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
