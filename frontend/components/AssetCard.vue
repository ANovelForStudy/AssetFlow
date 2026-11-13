<script setup lang="ts">
import { FileText, MoreHorizontal } from "@lucide/vue";
import type { Asset } from "~/types/asset";
defineProps<{ asset: Asset }>();
const formatSize = (size: number) => `${(size / 1_000_000).toFixed(size > 1_000_000 ? 1 : 2)} MB`;
</script>
<template><NuxtLink :to="`/assets/${asset.id}`" class="group overflow-hidden rounded-xl border bg-[var(--surface)] transition hover:-translate-y-0.5 hover:shadow-md"><div class="relative aspect-[4/3] overflow-hidden bg-slate-100"><img v-if="asset.type === 'image'" :src="asset.preview" :alt="asset.name" class="size-full object-cover transition duration-300 group-hover:scale-105" /><div v-else class="grid size-full place-items-center bg-gradient-to-br from-rose-50 to-slate-100"><FileText class="size-14 text-rose-500" /></div><div class="absolute left-3 top-3"><AssetStatusBadge :status="asset.status" /></div></div><div class="p-4"><div class="flex items-start justify-between gap-2"><p class="truncate text-sm font-semibold">{{ asset.name }}</p><MoreHorizontal class="size-4 shrink-0 text-slate-400" /></div><p class="mt-1 text-xs text-[var(--muted)]">{{ asset.dimensions }} · {{ formatSize(asset.size) }}</p><p class="mt-3 text-xs text-[var(--muted)]">{{ asset.owner }}</p></div></NuxtLink></template>
