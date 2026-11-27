<script setup lang="ts">
import { useQuery, useQueryClient } from "@tanstack/vue-query";
import type { AssetResponse } from "~/repositories/assets.http";
const route = useRoute();
const api = useApi();
const cache = useQueryClient();
const error = ref("");
const session = useSession();
const confirmingDelete = ref(false);
const deleting = ref(false);
async function removeAsset(): Promise<void> {
  deleting.value = true;
  try {
    await api(`/api/assets/${id}`, { method: "DELETE" });
    await cache.invalidateQueries({ queryKey: ["assets"] });
    await navigateTo("/assets");
  } catch {
    error.value = "Deletion failed. Please try again.";
  } finally {
    deleting.value = false;
  }
}
const id = String(route.params.id);
const { data: asset, error: loadingError } = useQuery({
  queryKey: ["asset", computed(() => session.user.value?.id), id],
  queryFn: () => api<AssetResponse>(`/api/assets/${id}`),
  refetchInterval: 3_000,
});
const permissions = useQuery({
  queryKey: ["asset-permissions", computed(() => session.user.value?.id), id],
  queryFn: () => api<string[]>(`/api/assets/${id}/permissions`),
  refetchInterval: 3_000,
});
async function download(): Promise<void> {
  try {
    const blob = await api<Blob>(`/api/assets/${id}/content`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = asset.value?.original_filename ?? "download";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1_000);
  } catch {
    error.value = "Download failed. Please try again.";
  }
}
</script>
<template>
  <section class="p-6 lg:p-10">
    <NuxtLink to="/assets" class="text-sm text-indigo-500"
      >← Back to library</NuxtLink
    >
    <div v-if="asset && !loadingError" class="mt-8 grid gap-10 lg:grid-cols-2">
      <div class="aspect-square rounded-2xl bg-slate-100 p-10">
        <AssetPreview
          :id="id"
          :version-id="asset.current_version_id"
          :ready="asset.status === 'ready'"
          :name="asset.original_filename"
        />
      </div>
      <div>
        <AssetStatusBadge :status="asset.status" />
        <h1 class="mt-5 break-words text-3xl font-semibold">
          {{ asset.original_filename }}
        </h1>
        <dl class="mt-8 space-y-4 text-sm">
          <div>
            <dt class="text-slate-400">File type</dt>
            <dd>{{ asset.content_type }}</dd>
          </div>
          <div>
            <dt class="text-slate-400">Size</dt>
            <dd>{{ (asset.size_bytes / 1_000_000).toFixed(2) }} MB</dd>
          </div>
          <div>
            <dt class="text-slate-400">Uploaded</dt>
            <dd>{{ new Date(asset.created_at).toLocaleString() }}</dd>
          </div>
        </dl>
        <p v-if="asset.processing_error" class="mt-5 text-sm text-rose-600">
          {{ asset.processing_error }}
        </p>
        <button
          class="mt-8 rounded-xl bg-indigo-600 px-6 py-3 text-sm text-white"
          @click="download"
        >
          Download original
        </button>
        <button
          v-if="
            !permissions.error.value &&
            permissions.data.value?.includes('assets:delete') &&
            !confirmingDelete
          "
          class="ml-3 rounded-xl border border-rose-300 px-6 py-3 text-sm text-rose-600"
          @click="confirmingDelete = true"
        >
          Move to trash
        </button>
        <div
          v-if="
            confirmingDelete &&
            !permissions.error.value &&
            permissions.data.value?.includes('assets:delete')
          "
          role="alertdialog"
          aria-label="Confirm asset deletion"
          class="mt-5 rounded-xl border border-rose-300 p-4"
        >
          <p>
            Move this asset and all its versions to the trash? You can restore
            them for 30 days.
          </p>
          <div class="mt-4 flex gap-4">
            <button
              :disabled="deleting"
              class="rounded-lg bg-rose-600 px-4 py-2 text-white"
              @click="removeAsset"
            >
              {{ deleting ? "Deleting…" : "Move to trash" }}</button><button
              :disabled="deleting"
              @click="confirmingDelete = false"
            >
              Cancel
            </button>
          </div>
        </div>
        <p v-if="error" role="alert" class="mt-4 text-rose-600">{{ error }}</p>
      </div>
    </div>
    <p v-else-if="loadingError" role="alert" class="mt-8">
      Asset unavailable or access denied.
    </p>
    <p v-else class="mt-8">Loading asset…</p>
    <VersionsHistory
      v-if="asset && !loadingError"
      :asset-id="id"
      :current-id="asset.current_version_id"
      :editable="
        !permissions.error.value &&
        Boolean(permissions.data.value?.includes('assets:upload'))
      "
    />
  </section>
</template>
