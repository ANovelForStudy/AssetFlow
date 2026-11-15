import {
  defaultPreferences,
  parsePreferences,
  type Preferences,
} from "~/lib/preferences";

export function usePreferences() {
  return useState<Preferences>("preferences", () => ({
    ...defaultPreferences,
  }));
}

export function initializePreferences(): void {
  const session = useSession();
  const settings = usePreferences();
  const colorMode = useColorMode();
  const identity = computed(() => session.user.value?.id);
  watch(
    identity,
    (id) => {
      let value: unknown;
      try {
        value = id
          ? JSON.parse(
              localStorage.getItem(`assetflow:preferences:${id}`) ?? "null",
            )
          : null;
      } catch {
        value = null;
      }
      settings.value = parsePreferences(value);
      colorMode.preference = settings.value.theme;
    },
    { immediate: true },
  );
  watch(
    settings,
    (value) => {
      colorMode.preference = value.theme;
      if (!identity.value) return;
      try {
        localStorage.setItem(
          `assetflow:preferences:${identity.value}`,
          JSON.stringify(value),
        );
      } catch {
        /* Keep preferences in memory when browser storage is unavailable. */
      }
    },
    { deep: true },
  );
}
