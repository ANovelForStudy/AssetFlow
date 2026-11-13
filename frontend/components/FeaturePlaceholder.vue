<script setup lang="ts">
defineProps<{ eyebrow: string; title: string; description: string }>();
</script>

<template>
  <div class="px-5 py-8 lg:px-10">
    <p class="text-sm font-medium text-indigo-600">{{ eyebrow }}</p>
    <h1 class="mt-1 text-2xl font-semibold tracking-tight">{{ title }}</h1>
    <div class="mt-8 rounded-2xl border border-dashed bg-[var(--surface)] p-10 text-sm text-[var(--muted)]">
      {{ description }}
    </div>
  </div>
</template>
