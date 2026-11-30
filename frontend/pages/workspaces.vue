<script setup lang="ts">
import { canReadActivity } from "~/lib/activity";
import Activity from "~/components/workspaces/Activity.vue";
import { canEdit, canManage } from "~/lib/workspaces";
import NameForm from "~/components/workspaces/NameForm.vue";
import Members from "~/components/workspaces/Members.vue";
import Invitations from "~/components/workspaces/Invitations.vue";
const team = useWorkspaces();
const session = useSession();
const route = useRoute();
const view = ref<"overview" | "activity">("overview");
const canViewActivity = computed(() =>
  canReadActivity(team.current.value?.role),
);
watch(team.selected, () => (view.value = "overview"));
watch(canViewActivity, (allowed) => {
  if (!allowed) view.value = "overview";
});
team.selected.value =
  typeof route.query.workspace === "string" ? route.query.workspace : "";
</script>
<template>
  <section class="space-y-8 px-6 py-10 lg:px-10">
    <div>
      <p class="text-xs uppercase tracking-widest text-indigo-500">
        Better together
      </p>
      <h1 class="mt-3 text-3xl font-semibold">Team workspaces</h1>
      <p class="mt-3 text-slate-500">
        Shared collections, explicit access, one place for your team.
      </p>
    </div>
    <NameForm
      v-if="session.can('assets:upload')"
      label="Create workspace"
      :busy="team.busy.value"
      @submit="team.createWorkspace"
    />
    <p v-if="team.failure.value" role="alert" class="text-rose-600">
      {{ team.failure.value }}
    </p>
    <p v-if="team.workspaces.error.value" role="alert">
      Unable to load workspaces. Please refresh.
    </p>
    <label class="block"
      >Workspace<select
        v-model="team.selected.value"
        class="ml-3 rounded-xl border bg-[var(--surface)] p-3"
      >
        <option value="">Choose a workspace</option>
        <option
          v-for="workspace in team.workspaces.data.value"
          :key="workspace.id"
          :value="workspace.id"
        >
          {{ workspace.name }} · {{ workspace.role }}
        </option>
      </select></label
    >
    <p
      v-if="
        !team.workspaces.isPending.value && !team.workspaces.data.value?.length
      "
      class="rounded-2xl border border-dashed p-10 text-slate-500"
    >
      Create your first workspace or ask a teammate for an invitation link.
    </p>
    <div
      v-if="canViewActivity"
      class="flex gap-2"
      role="group"
      aria-label="Workspace view"
    >
      <button
        v-for="option in ['overview', 'activity'] as const"
        :key="option"
        type="button"
        :aria-pressed="view === option"
        class="rounded-xl border px-4 py-2 text-sm capitalize aria-pressed:border-indigo-500 aria-pressed:font-semibold"
        @click="view = option"
      >
        {{ option }}
      </button>
    </div>
    <Activity
      v-if="team.current.value && canViewActivity && view === 'activity'"
      :key="team.current.value.id"
      :workspace-id="team.current.value.id"
      :members="team.members.data.value ?? []"
    />
    <template v-else-if="team.current.value">
      <section class="space-y-4">
        <h2 class="text-xl font-semibold">Collections</h2>
        <NameForm
          v-if="canEdit(team.current.value.role)"
          label="Create collection"
          :busy="team.busy.value"
          @submit="team.createCollection"
        />
        <p v-if="team.collections.error.value" role="alert">
          Collections unavailable. Your access may have changed.
        </p>
        <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          <NuxtLink
            v-for="collection in team.collections.data.value"
            :key="collection.id"
            :to="`/collections/${collection.id}?workspace=${team.current.value.id}`"
            class="rounded-2xl border bg-[var(--surface)] p-6 hover:border-indigo-400"
            ><span class="text-2xl text-indigo-500">▧</span>
            <h3 class="mt-3 font-medium">{{ collection.name }}</h3>
            <p class="mt-2 text-sm text-slate-500">
              Shared with this workspace
            </p></NuxtLink
          >
        </div>
        <p
          v-if="team.collections.data.value?.length === 0"
          class="text-slate-500"
        >
          No collections yet.
        </p>
      </section>
      <Members
        v-if="!team.members.error.value"
        :key="team.selected.value + team.current.value.role"
        :members="team.members.data.value ?? []"
        :role="team.current.value.role"
        :busy="team.busy.value"
        @assign="team.assign"
      />
      <Invitations
        v-if="
          canManage(team.current.value.role) && !team.invitations.error.value
        "
        :key="team.selected.value + team.current.value.role"
        :invitations="team.invitations.data.value ?? []"
        :role="team.current.value.role"
        :link="team.invitationLink.value"
        :busy="team.busy.value"
        @invite="team.invite"
        @revoke="team.revoke"
      />
    </template>
  </section>
</template>
