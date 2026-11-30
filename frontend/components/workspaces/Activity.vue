<script setup lang="ts">
import { useQuery } from "@tanstack/vue-query";
import { activityActions, activityPath } from "~/lib/activity";
import type { ActivityPage } from "~/lib/activity";
import type { WorkspaceMember } from "~/lib/workspaces";

const props = defineProps<{
  workspaceId: string;
  members: WorkspaceMember[];
}>();
const api = useApi();
const session = useSession();
const identity = computed(() => session.user.value?.id);
const actor = ref("");
const action = ref("");
const history = ref<string[]>([]);
const cursor = computed(() => history.value.at(-1));
const path = computed(() =>
  activityPath(props.workspaceId, {
    actor: actor.value,
    action: action.value,
    cursor: cursor.value,
  }),
);
watch([actor, action], () => (history.value = []), { flush: "sync" });

const queryKey = computed(
  () =>
    [
      "workspaces",
      identity.value,
      props.workspaceId,
      "activity",
      path.value,
    ] as const,
);
const { data, isPending, isFetching, isError, refetch } = useQuery({
  queryKey,
  queryFn: ({ queryKey: [, , , , requestPath] }) =>
    api<ActivityPage>(requestPath),
  enabled: computed(() => Boolean(identity.value)),
  retry: false,
});

const dateTime = new Intl.DateTimeFormat(undefined, {
  dateStyle: "medium",
  timeStyle: "short",
});
const field = "rounded-xl border bg-[var(--surface)] px-3 py-2";
const button = "rounded-xl border px-3 py-2 text-sm disabled:opacity-50";
</script>

<template>
  <section class="space-y-4" aria-labelledby="activity-heading">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <h2 id="activity-heading" class="text-xl font-semibold">Activity</h2>
      <button
        type="button"
        :class="button"
        :disabled="isFetching"
        @click="refetch()"
      >
        Refresh
      </button>
    </div>
    <div class="flex flex-wrap gap-3">
      <label class="grid gap-1 text-sm">
        Event
        <select v-model="action" :class="field">
          <option value="">All events</option>
          <option
            v-for="(label, value) in activityActions"
            :key="value"
            :value="value"
          >
            {{ label }}
          </option>
        </select>
      </label>
      <label class="grid gap-1 text-sm">
        Actor
        <select v-model="actor" :class="field">
          <option value="">All actors</option>
          <option
            v-if="actor && !members.some((member) => member.user_id === actor)"
            :value="actor"
          >
            {{ actor }}
          </option>
          <option
            v-for="member in members"
            :key="member.user_id"
            :value="member.user_id"
          >
            {{ member.display_name || member.user_id }}
          </option>
        </select>
      </label>
    </div>
    <p v-if="isError" role="alert">
      Activity unavailable. Your access may have changed.
    </p>
    <p v-else-if="isPending" role="status">Loading activityвЂ¦</p>
    <p
      v-else-if="!data?.entries.length"
      class="rounded-xl border border-dashed p-6 text-slate-500"
    >
      {{
        actor || action
          ? "No events match these filters."
          : "No activity recorded yet."
      }}
    </p>
    <ol v-else class="divide-y rounded-2xl border bg-[var(--surface)]">
      <li
        v-for="entry in data.entries"
        :key="entry.id"
        class="grid gap-1 p-4 sm:grid-cols-[1fr_auto]"
      >
        <div class="min-w-0 space-y-1">
          <p class="font-medium">{{ activityActions[entry.action] }}</p>
          <p class="break-words text-sm">
            {{ entry.resource_label || entry.resource_id }}
          </p>
          <p
            v-if="entry.previous_role || entry.new_role"
            class="text-sm text-slate-500"
          >
            <template v-if="entry.previous_role && entry.new_role">
              {{ entry.previous_role }} в†’ {{ entry.new_role }}
            </template>
            <template v-else>{{
              entry.new_role || entry.previous_role
            }}</template>
          </p>
        </div>
        <div class="min-w-0 space-y-1 text-sm sm:text-right">
          <time :datetime="entry.occurred_at" class="block text-slate-500">
            {{ dateTime.format(new Date(entry.occurred_at)) }}
          </time>
          <button
            type="button"
            class="break-all underline"
            @click="actor = entry.actor_id"
          >
            {{ entry.actor_name || entry.actor_id }}
          </button>
        </div>
      </li>
    </ol>
    <div
      v-if="history.length || data?.next_cursor"
      class="flex justify-end gap-2"
    >
      <button
        type="button"
        :class="button"
        :disabled="!history.length || isFetching"
        @click="history.pop()"
      >
        Previous
      </button>
      <button
        type="button"
        :class="button"
        :disabled="!data?.next_cursor || isFetching"
        @click="data?.next_cursor && history.push(data.next_cursor)"
      >
        Next
      </button>
    </div>
  </section>
</template>
