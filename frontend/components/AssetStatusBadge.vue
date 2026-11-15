<script setup lang="ts">
import type { AssetStatus } from "~/types/asset";
defineProps<{ status: AssetStatus }>();
const classes = {
  ready: "bg-emerald-50 text-emerald-700",
  processing: "bg-amber-50 text-amber-700",
  failed: "bg-rose-50 text-rose-700",
};
</script>
<template>
  <span
    :class="[
      'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium',
      classes[status],
    ]"
    ><span class="size-1.5 rounded-full bg-current" />{{
      status.toUpperCase()
    }}</span
  >
</template>
