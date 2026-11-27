<script setup lang="ts">
import { useQuery, useQueryClient } from "@tanstack/vue-query";
import type { AssetResponse } from "~/repositories/assets.http";

const api = useApi();
const session = useSession();
const route = useRoute();
const cache = useQueryClient();
const collection = computed(() => String(route.query.collection ?? ""));
const offset = ref(0);
const pageSize = 20;
const busy = ref(false);
const error = ref("");
const confirmation = ref<string | null>(null);
const trash = useQuery({
  queryKey: [
    "trash",
    computed(() => session.user.value?.id),
    collection,
    offset,
  ],
  queryFn: () =>
    api<AssetResponse[]>(
      `/api/assets/trash?limit=${pageSize}&offset=${offset.value}${collection.value ? `&collection_id=${encodeURIComponent(collection.value)}` : ""}`,
    ),
  refetchInterval: 5_000,
});
watch(collection, () => {
  offset.value = 0;
  confirmation.value = null;
});
async function act(id: string, purge: boolean): Promise<void> {
  busy.value = true;
  error.value = "";
  try {
    await api(`/api/assets/${id}/${purge ? "purge" : "restore"}`, {
      method: purge ? "DELETE" : "POST",
    });
    confirmation.value = null;
    await Promise.all([
      cache.invalidateQueries({ queryKey: ["trash"] }),
      cache.invalidateQueries({ queryKey: ["assets"] }),
      cache.invalidateQueries({ queryKey: ["asset"] }),
    ]);
  } catch {
    error.value =
      "The operation failed. The recovery period may have expired or your permissions may have changed.";
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="space-y-6 p-6 lg:p-10">
    <div>
      <p class="text-xs uppercase tracking-widest text-indigo-500">
        {{ collection ? "Collection" : "Personal library" }}
      </p>
      <h1 class="mt-3 text-3xl font-semibold">Trash</h1>
      <p class="mt-3 max-w-2xl text-sm text-slate-500">
        Deleted assets keep all their versions for 30 days. Restore an asset to
        make it available again. Permanent deletion cannot be undone.
      </p>
    </div>
    <p v-if="error" role="alert" class="text-rose-600">{{ error }}</p>
    <p v-if="trash.error.value" role="alert">
      Trash unavailable or access denied. Collection recovery requires the owner
      or admin role.
    </p>
    <p v-else-if="trash.isPending.value">Loading trash…</p>
    <template v-else>
      <p
        v-if="!trash.data.value?.length"
        class="rounded-2xl border border-dashed p-12 text-center text-slate-500"
      >
        No deleted assets on this page.
      </p>
      <article
        v-for="asset in trash.data.value"
        :key="asset.id"
        class="rounded-2xl border bg-[var(--surface)] p-5"
      >
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 class="break-all font-medium">{{ asset.original_filename }}</h2>
            <p class="mt-2 text-xs text-slate-500">
              Recover before
              {{
                asset.purge_after
                  ? new Date(asset.purge_after).toLocaleString()
                  : "—"
              }}
            </p>
          </div>
          <div class="flex gap-4 text-sm">
            <button
              class="text-indigo-500"
              :disabled="
                busy ||
                Boolean(
                  asset.purge_after &&
                  Date.parse(asset.purge_after) <= Date.now(),
                )
              "
              @click="act(asset.id, false)"
            >
              Restore all versions</button
            ><button
              class="text-rose-600"
              :disabled="busy"
              @click="confirmation = asset.id"
            >
              Delete permanently
            </button>
          </div>
        </div>
        <div
          v-if="confirmation === asset.id"
          role="alertdialog"
          aria-label="Confirm permanent deletion"
          class="mt-5 rounded-xl border border-rose-300 p-4"
        >
          <p class="text-sm">
            Permanently delete this asset, every original version and every
            preview? This cannot be undone.
          </p>
          <div class="mt-4 flex gap-4 text-sm">
            <button
              class="rounded-lg bg-rose-600 px-4 py-2 text-white"
              :disabled="busy"
              @click="act(asset.id, true)"
            >
              {{
                busy ? "Deleting…" : "Delete all versions permanently"
              }}</button><button :disabled="busy" @click="confirmation = null">
              Cancel
            </button>
          </div>
        </div>
      </article>
      <div class="flex justify-between text-sm">
        <button :disabled="offset === 0 || busy" @click="offset -= pageSize">
          Previous</button
        ><span>Page {{ offset / pageSize + 1 }}</span
        ><button
          :disabled="(trash.data.value?.length ?? 0) < pageSize || busy"
          @click="offset += pageSize"
        >
          Next
        </button>
      </div>
    </template>
  </section>
</template>
