<script setup lang="ts">
import { UploadCloud, X } from "@lucide/vue";
import { toTypedSchema } from "@vee-validate/zod";
import { useForm } from "vee-validate";
import { SUPPORTED_UPLOAD_TYPES, uploadSchema } from "~/lib/asset-schema";
const props = defineProps<{ collectionId?: string }>();
const open = defineModel<boolean>({ default: false });
const input = ref<HTMLInputElement>();
const { t } = useI18n();
const upload = useUploadAssets(toRef(props, "collectionId"));
const { handleSubmit, setFieldValue, errors, values, submitCount, resetForm } =
  useForm({
    validationSchema: toTypedSchema(uploadSchema),
    initialValues: { files: [] as File[] },
  });
const selectFiles = (event: Event) =>
  setFieldValue(
    "files",
    Array.from((event.target as HTMLInputElement).files ?? []),
  );
const failure = ref("");
watch(open, (value) => {
  if (value) {
    resetForm();
    failure.value = "";
  }
});
const submit = handleSubmit(async ({ files }) => {
  failure.value = "";
  try {
    await upload.mutateAsync(files);
    open.value = false;
  } catch {
    failure.value = "Upload failed. Check file size and type, then try again.";
  }
});
</script>
<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 grid place-items-center bg-slate-950/35 p-4"
    @click.self="open = false"
  >
    <section
      class="w-full max-w-lg rounded-2xl bg-[var(--surface)] p-6 shadow-xl"
    >
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-lg font-semibold">{{ t("upload.title") }}</h2>
          <p class="mt-1 text-sm text-[var(--muted)]">
            {{ t("upload.supported") }}
          </p>
        </div>
        <button class="rounded-md p-1" @click="open = false">
          <X class="size-5" />
        </button>
      </div>
      <p v-if="failure" role="alert" class="mt-4 text-sm text-rose-600">
        {{ failure }}
      </p>
      <form class="mt-6" @submit.prevent="submit">
        <button
          type="button"
          class="grid w-full place-items-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-12 text-center hover:border-indigo-400 dark:bg-slate-900"
          @click="input?.click()"
        >
          <UploadCloud class="mb-3 size-8 text-indigo-600" /><span
            class="text-sm font-medium"
            >{{ t("upload.hint") }}</span
          ><span
            v-if="values.files?.length"
            class="mt-2 text-xs text-[var(--muted)]"
            >{{ values.files.length }} file(s) selected</span
          ></button
        ><input
          ref="input"
          class="hidden"
          type="file"
          multiple
          :accept="SUPPORTED_UPLOAD_TYPES.join(',')"
          @change="selectFiles"
        />
        <p
          v-if="errors.files && (submitCount > 0 || values.files?.length)"
          class="mt-2 text-sm text-rose-600"
        >
          {{ errors.files }}
        </p>
        <div class="mt-6 flex justify-end gap-3">
          <button
            type="button"
            class="rounded-lg px-4 py-2 text-sm"
            @click="open = false"
          >
            {{ t("upload.cancel") }}</button><button
            :disabled="upload.isPending.value"
            class="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            {{ upload.isPending.value ? "Uploading…" : t("upload.complete") }}
          </button>
        </div>
      </form>
    </section>
  </div>
</template>
