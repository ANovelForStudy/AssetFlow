<script setup lang="ts">
import { Plus, Search } from "@lucide/vue";
const session = useSession();
const search = ref("");
const dialogOpen = ref(false);
const { data: assets, isPending, error } = useAssets(search);
const preferences = usePreferences();
const sortedAssets = computed(() =>
  [...(assets.value ?? [])].sort((left, right) => {
    if (preferences.value.sort === "name")
      return left.name.localeCompare(right.name);
    if (preferences.value.sort === "size") return right.size - left.size;
    return right.createdAt.localeCompare(left.createdAt);
  }),
);
const gridClasses = computed(
  () =>
    ({
      large: "grid gap-6 sm:grid-cols-2 xl:grid-cols-3",
      medium: "grid gap-5 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4",
      small:
        "grid gap-3 grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 2xl:grid-cols-6",
      table: "",
    })[preferences.value.view],
);
</script>
<template>
  <section class="px-6 py-10 lg:px-10">
    <div class="flex flex-wrap items-end justify-between gap-5">
      <div>
        <p
          class="text-xs font-medium uppercase tracking-widest text-indigo-500"
        >
          Your digital workspace
        </p>
        <h1 class="mt-3 text-3xl font-semibold tracking-tight">
          Asset library<span class="ml-3 text-lg text-slate-400">{{
            assets?.length ?? 0
          }}</span>
        </h1>
        <p class="mt-3 text-sm text-slate-500">
          Everything you need, ready for what comes next.
        </p>
      </div>
      <button
        v-if="session.can('assets:upload')"
        class="flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-medium text-white"
        @click="dialogOpen = true"
      >
        <Plus class="size-4" />Upload files
      </button>
    </div>
    <div
      class="my-8 flex items-center gap-3 rounded-xl border bg-[var(--surface)] px-4 py-3 sm:max-w-md"
    >
      <Search class="size-4 text-slate-400" /><input
        v-model="search"
        aria-label="Search assets"
        placeholder="Search by filename…"
        class="w-full bg-transparent text-sm outline-none"
      />
    </div>
    <p v-if="error" role="alert" class="text-rose-600">
      Unable to load your library. Please try again.
    </p>
    <div class="mb-6 flex flex-wrap items-center gap-4 text-sm">
      <label
        >View
        <select
          v-model="preferences.view"
          class="ml-2 rounded-lg border bg-[var(--surface)] p-2"
        >
          <option value="large">Large</option>
          <option value="medium">Medium</option>
          <option value="small">Small</option>
          <option value="table">Table</option>
        </select></label
      >
      <label
        >Sort
        <select
          v-model="preferences.sort"
          class="ml-2 rounded-lg border bg-[var(--surface)] p-2"
        >
          <option value="newest">Newest first</option>
          <option value="name">Filename</option>
          <option value="size">Largest first</option>
        </select></label
      >
      <label
        >Theme
        <select
          v-model="preferences.theme"
          class="ml-2 rounded-lg border bg-[var(--surface)] p-2"
        >
          <option value="system">System</option>
          <option value="light">Light</option>
          <option value="dark">Dark</option>
        </select></label
      >
    </div>
    <p v-if="!session.can('assets:read')" role="status">
      Your roles do not grant access to the asset library. Contact an
      administrator.
    </p>
    <p v-else-if="isPending" class="text-sm text-slate-400">
      Loading your library…
    </p>
    <div
      v-else-if="assets?.length && preferences.view === 'table'"
      class="overflow-x-auto rounded-xl border"
    >
      <table class="w-full text-left text-sm">
        <thead class="bg-[var(--surface)]">
          <tr>
            <th class="p-4">Name</th>
            <th class="p-4">Status</th>
            <th class="p-4">Type</th>
            <th class="p-4">Size</th>
            <th class="p-4">Uploaded</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="asset in sortedAssets" :key="asset.id" class="border-t">
            <td class="p-4">
              <NuxtLink
                :to="`/assets/${asset.id}`"
                class="text-indigo-500 hover:underline"
                >{{ asset.name }}</NuxtLink
              >
            </td>
            <td class="p-4"><AssetStatusBadge :status="asset.status" /></td>
            <td class="p-4">{{ asset.mimeType }}</td>
            <td class="p-4">{{ (asset.size / 1_024).toFixed(1) }} KiB</td>
            <td class="p-4">
              {{ new Date(asset.createdAt).toLocaleDateString() }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-else-if="assets?.length" :class="gridClasses">
      <AssetCard v-for="asset in sortedAssets" :key="asset.id" :asset="asset" />
    </div>
    <div v-else class="rounded-2xl border border-dashed py-24 text-center">
      <p class="text-4xl text-indigo-300">◇</p>
      <h2 class="mt-5 font-medium">A little space for your next big idea</h2>
      <p class="mt-2 text-sm text-slate-400">
        {{
          search
            ? "No files match your search."
            : session.can("assets:upload")
              ? "Upload your first image or document to get started."
              : "Your library is empty. Your current permissions allow viewing only."
        }}
      </p>
    </div>
    <UploadDialog v-if="session.can('assets:upload')" v-model="dialogOpen" />
  </section>
</template>
