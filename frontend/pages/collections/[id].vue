<script setup lang="ts">
import { useQuery } from "@tanstack/vue-query";
import { canEdit, type Workspace, type Collection } from "~/lib/workspaces";
const route = useRoute();
const api = useApi();
const session = useSession();
const id = computed(() => String(route.params.id));
const workspaceId = computed(() => String(route.query.workspace ?? ""));
const search = ref("");
const open = ref(false);
const workspaces = useQuery({
  queryKey: ["workspaces", computed(() => session.user.value?.id)],
  queryFn: () => api<Workspace[]>("/api/assets/workspaces"),
  refetchInterval: 5_000,
});
const workspace = computed(() =>
  workspaces.data.value?.find((item) => item.id === workspaceId.value),
);
const collections = useQuery({
  queryKey: [
    "workspaces",
    computed(() => session.user.value?.id),
    workspaceId,
    "collections",
  ],
  enabled: computed(() => Boolean(workspace.value)),
  queryFn: () =>
    api<Collection[]>(
      `/api/assets/workspaces/${workspaceId.value}/collections`,
    ),
});
const collection = computed(() =>
  collections.data.value?.find((item) => item.id === id.value),
);
const { data: assets, isPending, error } = useAssets(search, id);
const writable = computed(() => !error.value && canEdit(workspace.value?.role));
watch(writable, (value) => {
  if (!value) open.value = false;
});
</script>
<template>
  <section class="space-y-6 px-6 py-10 lg:px-10">
    <NuxtLink
      :to="`/workspaces?workspace=${workspaceId}`"
      class="text-sm text-indigo-500"
      >← Team workspace</NuxtLink
    >
    <div class="flex flex-wrap items-center justify-between gap-4">
      <div>
        <p class="text-xs uppercase tracking-widest text-indigo-500">
          Shared collection
        </p>
        <h1 class="mt-3 text-3xl font-semibold">
          {{ collection?.name ?? "Collection" }}
        </h1>
        <p class="mt-2 text-slate-500">
          {{ workspace?.name }} · {{ workspace?.role }}
        </p>
      </div>
      <button
        v-if="writable"
        class="rounded-xl bg-indigo-600 px-5 py-3 text-white"
        @click="open = true"
      >
        Upload files
      </button>
    </div>
    <NuxtLink
      v-if="
        !workspaces.error.value &&
        ['owner', 'admin'].includes(workspace?.role ?? '')
      "
      :to="`/trash?collection=${id}`"
      class="inline-block text-sm text-indigo-500"
      >Collection trash</NuxtLink
    >
    <input
      v-model="search"
      aria-label="Search collection"
      placeholder="Search this collection…"
      class="w-full max-w-md rounded-xl border bg-[var(--surface)] p-3"
    />
    <p v-if="error" role="alert">
      Collection unavailable or access denied. Your membership may have changed.
    </p>
    <p v-else-if="isPending">Loading collection…</p>
    <div
      v-else-if="assets?.length"
      class="grid gap-5 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4"
    >
      <AssetCard v-for="asset in assets" :key="asset.id" :asset="asset" />
    </div>
    <p
      v-else
      class="rounded-2xl border border-dashed p-12 text-center text-slate-500"
    >
      {{
        search
          ? "No matching files."
          : "This collection is ready for your first files."
      }}
    </p>
    <UploadDialog v-if="writable" v-model="open" :collection-id="id" />
  </section>
</template>
