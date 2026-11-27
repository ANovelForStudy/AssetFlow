<script setup lang="ts">
import { LayoutGrid, LogOut, Shield, Moon, Sun } from "@lucide/vue";
const session = useSession();
const colorMode = useColorMode();
initializePreferences();
const preferences = usePreferences();
useIntervalFn(session.refreshPrincipal, 30_000);
useEventListener(window, "focus", session.refreshPrincipal);
</script>
<template>
  <div class="min-h-screen bg-[var(--background)]">
    <aside
      class="fixed inset-y-0 hidden w-60 flex-col border-r bg-[var(--surface)] p-6 lg:flex"
    >
      <NuxtLink to="/assets" class="mb-12 text-xl font-semibold tracking-tight"
        ><span class="mr-2 text-indigo-600">◈</span>AssetFlow</NuxtLink
      >
      <NuxtLink
        to="/workspaces"
        class="mb-4 rounded-xl p-3 text-sm"
        active-class="bg-indigo-50 text-indigo-700"
        >Team workspaces</NuxtLink
      >
      <NuxtLink
        v-if="session.can('assets:delete')"
        to="/trash"
        class="mb-4 rounded-xl p-3 text-sm"
        active-class="bg-indigo-50 text-indigo-700"
        >Trash</NuxtLink
      >
      <p
        class="mb-3 text-[10px] font-semibold uppercase tracking-[.2em] text-slate-400"
      >
        Workspace
      </p>
      <NuxtLink
        to="/assets"
        class="flex items-center gap-3 rounded-xl p-3 text-sm"
        active-class="bg-indigo-50 text-indigo-700"
        ><LayoutGrid class="size-4" />Asset library</NuxtLink
      ><NuxtLink
        v-if="session.can('roles:read') || session.can('users:read')"
        to="/settings"
        class="mt-2 flex items-center gap-3 rounded-xl p-3 text-sm"
        active-class="bg-indigo-50 text-indigo-700"
        ><Shield class="size-4" />Access control</NuxtLink
      >
      <div
        class="mt-auto rounded-xl bg-indigo-50 p-4 text-xs leading-relaxed text-indigo-800"
      >
        One organized place for every file.<br /><span class="text-indigo-400"
          >Originals stay private.</span
        >
      </div>
    </aside>
    <main class="lg:pl-60">
      <header
        class="flex h-20 items-center justify-between border-b px-6 lg:px-10"
      >
        <NuxtLink to="/assets" class="text-sm font-medium"
          >AssetFlow
          <span class="ml-2 text-slate-400">/ Workspace</span></NuxtLink
        >
        <div class="flex items-center gap-4">
          <NuxtLink
            v-if="session.can('assets:delete')"
            to="/trash"
            class="text-sm lg:hidden"
            >Trash</NuxtLink
          >
          <NuxtLink to="/workspaces" class="text-sm lg:hidden">Teams</NuxtLink>
          <NuxtLink
            v-if="session.can('roles:read') || session.can('users:read')"
            to="/settings"
            class="text-sm lg:hidden"
            >Access</NuxtLink
          ><button
            aria-label="Toggle theme"
            @click="
              preferences.theme = colorMode.value === 'dark' ? 'light' : 'dark'
            "
          >
            <Sun v-if="colorMode.value === 'dark'" class="size-4" /><Moon
              v-else
              class="size-4"
            /></button
          ><span class="text-sm"
            >{{ session.user.value?.username
            }}<span class="ml-2 text-xs text-slate-400">{{
              session.user.value?.roles.join(" · ")
            }}</span></span
          ><button aria-label="Sign out" @click="session.logout">
            <LogOut class="size-4" />
          </button>
        </div>
      </header>
      <slot />
    </main>
  </div>
</template>
