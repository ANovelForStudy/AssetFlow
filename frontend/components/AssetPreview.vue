<script setup lang="ts">
const props = defineProps<{
  id: string;
  ready: boolean;
  name: string;
  versionId?: string | null;
}>();
const api = useApi();
const source = ref("");
let generation = 0;
watch(
  () => [props.id, props.ready, props.versionId],
  async () => {
    const current = ++generation;
    if (source.value) URL.revokeObjectURL(source.value);
    source.value = "";
    if (!props.ready) return;
    try {
      const blob = await api<Blob>(
        `/api/assets/${props.id}/content?preview=true${props.versionId ? `&version_id=${props.versionId}` : ""}`,
        { responseType: "blob" },
      );
      if (current === generation) source.value = URL.createObjectURL(blob);
    } catch {
      /* Keep the placeholder when a preview is unavailable. */
    }
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  generation++;
  if (source.value) URL.revokeObjectURL(source.value);
});
</script>
<template>
  <img
    v-if="source"
    :src="source"
    :alt="name"
    class="size-full object-contain"
  />
  <div
    v-else
    class="grid size-full place-items-center text-4xl text-indigo-300"
  >
    ◇
  </div>
</template>
