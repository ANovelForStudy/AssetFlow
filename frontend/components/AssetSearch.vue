<script setup lang="ts">
import { Search } from "@lucide/vue";
const model = defineModel<string>({ default: "" });
const { t } = useI18n();
</script>
<template><label class="relative hidden w-full max-w-md md:block"><Search class="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-400" /><input v-model="model" :placeholder="t('header.search')" class="h-10 w-full rounded-lg border bg-[var(--surface)] pl-10 pr-3 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" /></label></template>
