<script setup lang="ts">
import z from "zod";
import { toTypedSchema } from "@vee-validate/zod";
import { useForm } from "vee-validate";
const { t } = useI18n();
const { handleSubmit, errors, defineField } = useForm({ validationSchema: toTypedSchema(z.object({ email: z.string().email(), password: z.string().min(8) })) });
const [email, emailAttrs] = defineField("email"); const [password, passwordAttrs] = defineField("password");
const submit = handleSubmit(() => navigateTo('/assets'));
definePageMeta({ layout: false });
</script>
<template><main class="grid min-h-screen place-items-center bg-slate-50 p-6"><section class="w-full max-w-sm rounded-2xl border bg-white p-8 shadow-sm"><NuxtLink to="/assets" class="mb-8 flex items-center gap-2 text-lg font-semibold"><span class="grid size-8 place-items-center rounded-lg bg-indigo-600 text-white">A</span>AssetFlow</NuxtLink><h1 class="text-2xl font-semibold">{{ t('auth.welcome') }}</h1><p class="mt-2 text-sm text-slate-500">{{ t('auth.signIn') }}</p><form class="mt-7 space-y-4" @submit.prevent="submit"><label class="block text-sm font-medium">{{ t('auth.email') }}<input v-model="email" v-bind="emailAttrs" type="email" class="mt-1.5 w-full rounded-lg border px-3 py-2.5" /><span class="text-xs text-rose-600">{{ errors.email }}</span></label><label class="block text-sm font-medium">{{ t('auth.password') }}<input v-model="password" v-bind="passwordAttrs" type="password" class="mt-1.5 w-full rounded-lg border px-3 py-2.5" /><span class="text-xs text-rose-600">{{ errors.password }}</span></label><button class="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-medium text-white">{{ t('auth.submit') }}</button></form><p class="mt-5 text-center text-xs text-slate-500">{{ t('auth.demo') }}</p></section></main></template>
