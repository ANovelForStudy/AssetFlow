<script setup lang="ts">
import type { Invitation, WorkspaceRole } from "~/lib/workspaces";
defineProps<{
  invitations: Invitation[];
  role: WorkspaceRole;
  link: string;
  busy: boolean;
}>();
const emit = defineEmits<{
  invite: [role: WorkspaceRole];
  revoke: [id: string];
}>();
const desired = ref<WorkspaceRole>("viewer");
</script>
<template>
  <section class="rounded-2xl border p-5">
    <h2 class="text-lg font-semibold">Invite a teammate</h2>
    <p class="my-3 text-sm text-slate-500">
      Send the link privately. Anyone signed in with this link can join once,
      within 48 hours.
    </p>
    <form class="flex gap-3" @submit.prevent="emit('invite', desired)">
      <select
        v-model="desired"
        aria-label="Invitation role"
        class="rounded-lg border bg-[var(--surface)] p-2"
      >
        <option value="viewer">Viewer</option>
        <option value="editor">Editor</option>
        <option v-if="role === 'owner'" value="admin">Admin</option>
      </select>
      <button
        :disabled="busy"
        class="rounded-lg bg-indigo-600 px-4 py-2 text-white"
      >
        Create invitation
      </button>
    </form>
    <label v-if="link" class="mt-4 block text-sm"
      >Copy this link; it is shown only now.<input
        :value="link"
        readonly
        aria-label="Invitation link"
        class="mt-2 w-full rounded-lg border bg-[var(--surface)] p-3"
        @focus="($event.target as HTMLInputElement).select()"
    /></label>
    <ul class="mt-5 space-y-3 text-sm">
      <li
        v-for="invitation in invitations"
        :key="invitation.id"
        class="flex flex-wrap justify-between gap-3 border-t pt-3"
      >
        <span
          >{{ invitation.role.toUpperCase() }} ·
          {{
            invitation.consumed
              ? "Used or revoked"
              : `Expires ${new Date(invitation.expires_at).toLocaleString()}`
          }}</span
        ><button
          v-if="!invitation.consumed"
          :disabled="busy"
          class="text-rose-600"
          @click="emit('revoke', invitation.id)"
        >
          Revoke
        </button>
      </li>
    </ul>
  </section>
</template>
