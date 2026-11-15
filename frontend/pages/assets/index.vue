<script setup lang="ts">
import { Plus, Search } from "@lucide/vue";
const session = useSession();
const search = ref("");
const dialogOpen = ref(false);
const { data: assets, isPending, error } = useAssets(search);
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
    <p v-else-if="isPending" class="text-sm text-slate-400">
      Loading your library…
    </p>
    <div
      v-else-if="assets?.length"
      class="grid gap-5 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4"
    >
      <AssetCard v-for="asset in assets" :key="asset.id" :asset="asset" />
    </div>
    <div v-else class="rounded-2xl border border-dashed py-24 text-center">
      <p class="text-4xl text-indigo-300">◇</p>
      <h2 class="mt-5 font-medium">A little space for your next big idea</h2>
      <p class="mt-2 text-sm text-slate-400">
        {{
          search
            ? "No files match your search."
            : "Upload your first image or document to get started."
        }}
      </p>
    </div>
    <UploadDialog v-model="dialogOpen" />
  </section>
</template>
