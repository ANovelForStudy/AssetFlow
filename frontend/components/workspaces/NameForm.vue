<script setup lang="ts">
defineProps<{ label: string; busy: boolean }>();
const emit = defineEmits<{ submit: [name: string] }>();
const name = ref("");
function submit(): void {
  if (name.value.trim()) {
    emit("submit", name.value.trim());
    name.value = "";
  }
}
</script>
<template>
  <form class="flex flex-wrap gap-3" @submit.prevent="submit">
    <input
      v-model="name"
      :aria-label="label"
      :placeholder="label"
      required
      maxlength="100"
      class="rounded-xl border bg-[var(--surface)] px-4 py-2"
    />
    <button
      :disabled="busy || !name.trim()"
      class="rounded-xl bg-indigo-600 px-4 py-2 text-white disabled:opacity-50"
    >
      {{ label }}
    </button>
  </form>
</template>
