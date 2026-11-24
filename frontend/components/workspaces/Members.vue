<script setup lang="ts">
import {
  canAssign,
  type WorkspaceMember,
  type WorkspaceRole,
} from "~/lib/workspaces";
defineProps<{
  members: WorkspaceMember[];
  role: WorkspaceRole;
  busy: boolean;
}>();
const emit = defineEmits<{
  assign: [userId: string, role: WorkspaceRole | null];
}>();
const session = useSession();
const pendingRemoval = ref<string | null>(null);
function change(userId: string, event: Event): void {
  emit(
    "assign",
    userId,
    (event.target as HTMLSelectElement).value as WorkspaceRole,
  );
}
</script>
<template>
  <section class="rounded-2xl border p-5">
    <h2 class="mb-4 text-lg font-semibold">Members</h2>
    <p class="mb-4 text-sm text-slate-500">
      Roles apply to every collection in this workspace.
    </p>
    <ul class="space-y-4">
      <li
        v-for="member in members"
        :key="member.user_id"
        class="flex flex-wrap items-center gap-3 border-t pt-3"
      >
        <span class="min-w-0 flex-1 break-all text-sm">{{
          member.user_id === session.user.value?.id
            ? `You (${session.user.value.username})`
            : member.display_name || member.user_id
        }}</span>
        <select
          v-if="canAssign(role, member.role)"
          :value="member.role"
          :disabled="busy"
          :aria-label="`Role for ${member.user_id}`"
          class="rounded-lg border bg-[var(--surface)] p-2"
          @change="change(member.user_id, $event)"
        >
          <option value="viewer">Viewer</option>
          <option value="editor">Editor</option>
          <option v-if="role === 'owner'" value="admin">Admin</option>
        </select>
        <span v-else class="text-sm uppercase text-slate-500">{{
          member.role
        }}</span>
        <button
          v-if="canAssign(role, member.role)"
          :disabled="busy"
          class="text-sm text-rose-600"
          @click="pendingRemoval = member.user_id"
        >
          Remove
        </button>
      </li>
    </ul>
    <div
      v-if="pendingRemoval"
      role="alertdialog"
      aria-label="Remove member"
      class="mt-4 rounded-xl border border-rose-300 p-4"
    >
      <p>
        This member will lose access to all collections, including files they
        uploaded.
      </p>
      <button
        :disabled="busy"
        class="mr-4 mt-3 text-rose-600"
        @click="
          emit('assign', pendingRemoval, null);
          pendingRemoval = null;
        "
      >
        Confirm removal</button
      ><button @click="pendingRemoval = null">Cancel</button>
    </div>
  </section>
</template>
