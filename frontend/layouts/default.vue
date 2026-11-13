<script setup lang="ts">
import { Archive, Bell, FolderOpen, LayoutGrid, Moon, Settings, Sun } from "@lucide/vue";
const { t } = useI18n();
const colorMode = useColorMode();
const nav = [
  { label: "nav.assets", icon: LayoutGrid, to: "/assets" },
  { label: "nav.shared", icon: FolderOpen, to: "/shared" },
  { label: "nav.activity", icon: Archive, to: "/activity" },
];
</script>

<template>
  <div class="min-h-screen bg-[var(--background)]">
    <aside class="fixed inset-y-0 z-20 hidden w-64 border-r bg-[var(--surface)] p-5 lg:block">
      <NuxtLink to="/assets" class="mb-10 flex items-center gap-3 text-lg font-semibold"><span class="grid size-9 place-items-center rounded-xl bg-indigo-600 text-white">A</span>{{ t('brand') }}</NuxtLink>
      <nav class="space-y-1"><NuxtLink v-for="item in nav" :key="item.to" :to="item.to" class="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-[var(--muted)] transition hover:bg-slate-100 hover:text-slate-900 dark:hover:bg-slate-800 dark:hover:text-white" active-class="!bg-indigo-50 !text-indigo-700 dark:!bg-indigo-950 dark:!text-indigo-200"><component :is="item.icon" class="size-4" />{{ t(item.label) }}</NuxtLink></nav>
      <div class="absolute inset-x-5 bottom-5 border-t pt-4"><NuxtLink to="/settings" class="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-[var(--muted)]"><Settings class="size-4" />{{ t('nav.settings') }}</NuxtLink><button class="mt-2 flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm text-[var(--muted)]" @click="colorMode.preference = colorMode.value === 'dark' ? 'light' : 'dark'"><Sun v-if="colorMode.value === 'dark'" class="size-4" /><Moon v-else class="size-4" />Theme</button></div>
    </aside>
    <main class="lg:pl-64"><header class="sticky top-0 z-10 flex h-20 items-center justify-between border-b bg-[color:var(--background)]/90 px-5 backdrop-blur lg:px-10"><AssetSearch /><div class="flex items-center gap-3"><button aria-label="Notifications" class="grid size-9 place-items-center rounded-lg border bg-[var(--surface)]"><Bell class="size-4" /></button><div class="grid size-9 place-items-center rounded-full bg-indigo-100 text-sm font-semibold text-indigo-700">AM</div></div></header><slot /></main>
  </div>
</template>
