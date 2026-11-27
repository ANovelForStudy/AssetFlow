<script setup lang="ts">
import type { Asset } from "~/types/asset";
defineProps<{ asset: Asset }>();
</script>
<template>
  <NuxtLink
    :to="`/assets/${asset.id}`"
    class="group overflow-hidden rounded-2xl border bg-[var(--surface)] transition hover:-translate-y-1 hover:shadow-lg"
    ><div class="relative aspect-[4/3] bg-slate-100 p-6">
      <AssetPreview
        :id="asset.id"
        :version-id="asset.versionId"
        :ready="asset.status === 'ready'"
        :name="asset.name"
      />
      <div class="absolute left-3 top-3">
        <AssetStatusBadge :status="asset.status" />
      </div>
    </div>
    <div class="p-5">
      <h2 class="truncate text-sm font-medium">{{ asset.name }}</h2>
      <p class="mt-2 text-xs text-slate-400">
        {{ (asset.size / 1_000_000).toFixed(2) }} MB ·
        {{ new Date(asset.createdAt).toLocaleDateString() }}
      </p>
    </div></NuxtLink
  >
</template>
