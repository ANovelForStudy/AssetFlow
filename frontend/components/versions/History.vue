<script setup lang="ts">
import { useQuery, useQueryClient } from "@tanstack/vue-query";
import type { Version } from "~/types/version";

const props = defineProps<{
  assetId: string;
  currentId?: string | null;
  editable: boolean;
}>();
const api = useApi();
const session = useSession();
const cache = useQueryClient();
const offset = ref(0);
const pageSize = 10;
const busy = ref(false);
const error = ref("");
const analysis = ref<unknown>(null);
const selectedAnalysis = ref<number | null>(null);
const history = useQuery({
  queryKey: [
    "versions",
    computed(() => session.user.value?.id),
    computed(() => props.assetId),
    offset,
  ],
  queryFn: () =>
    api<Version[]>(
      `/api/assets/${props.assetId}/versions?limit=${pageSize}&offset=${offset.value}`,
    ),
  refetchInterval: 3_000,
});
async function refresh(): Promise<void> {
  await Promise.all([
    cache.invalidateQueries({ queryKey: ["versions"] }),
    cache.invalidateQueries({ queryKey: ["asset"] }),
    cache.invalidateQueries({ queryKey: ["assets"] }),
  ]);
}
async function upload(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  busy.value = true;
  error.value = "";
  try {
    if (file.size === 0 || file.size > 20 * 1_024 * 1_024)
      throw new Error("size");
    await api(
      `/api/assets/${props.assetId}/versions?filename=${encodeURIComponent(file.name)}`,
      {
        method: "POST",
        body: file,
        headers: { "Content-Type": file.type || "application/octet-stream" },
      },
    );
    offset.value = 0;
    await refresh();
  } catch {
    error.value =
      "Upload failed. Use a supported file up to 20 MiB and check your access.";
  } finally {
    busy.value = false;
    input.value = "";
  }
}
async function select(version: Version): Promise<void> {
  busy.value = true;
  error.value = "";
  try {
    await api(`/api/assets/${props.assetId}/versions/${version.id}/select`, {
      method: "POST",
    });
    await refresh();
  } catch {
    error.value =
      "This version could not be selected. Refresh and check your access.";
  } finally {
    busy.value = false;
  }
}
async function download(version: Version): Promise<void> {
  error.value = "";
  try {
    const blob = await api<Blob>(
      `/api/assets/${props.assetId}/content?version_id=${version.id}`,
      { responseType: "blob" },
    );
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = version.filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1_000);
  } catch {
    error.value = "Download unavailable. Check your access.";
  }
}
async function metadata(version: Version): Promise<void> {
  error.value = "";
  selectedAnalysis.value = version.number;
  analysis.value = null;
  try {
    analysis.value = await api(
      `/api/assets/${props.assetId}/metadata?version_id=${version.id}`,
    );
  } catch {
    error.value = "Metadata is temporarily unavailable.";
  }
}
watch(
  () => history.error.value,
  (value) => {
    if (value) {
      analysis.value = null;
      selectedAnalysis.value = null;
    }
  },
);
</script>
<template>
  <section class="mt-12 border-t pt-8" aria-label="Version history">
    <div class="flex flex-wrap items-start justify-between gap-5">
      <div>
        <h2 class="text-xl font-semibold">Version history</h2>
        <p class="mt-2 max-w-xl text-sm text-slate-500">
          Every upload keeps its original. The latest upload becomes current
          when processing succeeds; older versions remain available.
        </p>
      </div>
      <label
        v-if="editable && !history.error.value"
        class="rounded-xl border bg-[var(--surface)] px-4 py-3 text-sm"
      >
        {{ busy ? "Working…" : "Upload new version" }}
        <input
          type="file"
          class="mt-2 block max-w-64 text-xs"
          accept="image/jpeg,image/png,image/webp,image/gif,application/pdf,text/plain"
          :disabled="busy"
          @change="upload"
        />
      </label>
    </div>
    <p v-if="error" role="alert" class="mt-4 text-sm text-rose-600">
      {{ error }}
    </p>
    <p v-if="history.error.value" role="alert" class="mt-6">
      History unavailable or access denied.
    </p>
    <p v-else-if="history.isPending.value" class="mt-6">Loading versions…</p>
    <div v-else class="mt-6 space-y-3">
      <article
        v-for="version in history.data.value"
        :key="version.id"
        class="flex flex-wrap items-center justify-between gap-4 rounded-2xl border bg-[var(--surface)] p-5"
      >
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-3">
            <span class="font-semibold">v{{ version.number }}</span
            ><AssetStatusBadge :status="version.status" /><span
              v-if="version.id === currentId"
              class="rounded-full bg-indigo-100 px-3 py-1 text-xs text-indigo-700"
              >Current</span
            >
          </div>
          <p class="mt-3 break-all text-sm">{{ version.filename }}</p>
          <p class="mt-1 text-xs text-slate-500">
            {{ version.uploader_name || version.uploader_id }} ·
            {{ new Date(version.created_at).toLocaleString() }} ·
            {{ (version.size_bytes / 1_000_000).toFixed(2) }} MB
          </p>
          <p v-if="version.processing_error" class="mt-2 text-sm text-rose-600">
            {{ version.processing_error }}
          </p>
        </div>
        <div class="flex flex-wrap gap-4 text-sm text-indigo-500">
          <button @click="download(version)">Download</button
          ><button @click="metadata(version)">Metadata</button
          ><button
            v-if="
              editable && version.status === 'ready' && version.id !== currentId
            "
            :disabled="busy"
            @click="select(version)"
          >
            Make current
          </button>
        </div>
      </article>
      <div class="flex items-center justify-between py-3 text-sm">
        <button :disabled="offset === 0" @click="offset -= pageSize">
          Previous</button
        ><span>Page {{ offset / pageSize + 1 }}</span
        ><button
          :disabled="(history.data.value?.length ?? 0) < pageSize"
          @click="offset += pageSize"
        >
          Next
        </button>
      </div>
      <div v-if="selectedAnalysis !== null" class="rounded-xl border p-4">
        <div class="flex justify-between">
          <h3 class="text-sm font-semibold">
            Metadata · v{{ selectedAnalysis }}
          </h3>
          <button @click="selectedAnalysis = null">Close</button>
        </div>
        <pre class="mt-4 overflow-auto text-xs">{{
          analysis
            ? JSON.stringify(analysis, null, 2)
            : "Processing or projection pending."
        }}</pre>
      </div>
    </div>
  </section>
</template>
