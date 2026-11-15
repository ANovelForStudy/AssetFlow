<script setup lang="ts">
import { useQuery } from "@tanstack/vue-query";
import type { AssetResponse } from "~/repositories/assets.http";
const route = useRoute();
const api = useApi();
const error = ref("");
const id = String(route.params.id);
const { data: asset } = useQuery({
  queryKey: ["asset", id],
  queryFn: () => api<AssetResponse>(`/api/assets/${id}`),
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
    <div v-if="asset" class="mt-8 grid gap-10 lg:grid-cols-2">
      <div class="aspect-square rounded-2xl bg-slate-100 p-10">
        <AssetPreview
          :id="id"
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
        <p v-if="error" role="alert" class="mt-4 text-rose-600">{{ error }}</p>
      </div>
    </div>
    <p v-else class="mt-8">Loading asset…</p>
  </section>
</template>
