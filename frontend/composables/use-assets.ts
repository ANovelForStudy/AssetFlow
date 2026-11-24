import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/vue-query";
import { mapAsset, type AssetResponse } from "~/repositories/assets.http";

export function useAssets(
  search: Ref<string>,
  collectionId: Ref<string> = ref(""),
) {
  const api = useApi();
  const session = useSession();
  const debouncedSearch = refDebounced(search, 300);
  return useQuery({
    queryKey: [
      "assets",
      computed(() => session.user.value?.id),
      collectionId,
      debouncedSearch,
    ],
    enabled: computed(
      () => Boolean(collectionId.value) || session.can("assets:read"),
    ),
    placeholderData: (previous, query) =>
      query?.queryKey[2] === collectionId.value
        ? keepPreviousData(previous)
        : undefined,
    queryFn: async () => {
      const assets = await api<AssetResponse[]>(
        `${collectionId.value ? `/api/assets/collections/${collectionId.value}/assets` : "/api/assets"}?limit=100&query=${encodeURIComponent(debouncedSearch.value)}`,
      );
      return assets.map(mapAsset);
    },
    refetchInterval: 3_000,
  });
}

export function useUploadAssets(
  collectionId: Ref<string | undefined> = ref(undefined),
) {
  const client = useQueryClient();
  const api = useApi();
  return useMutation({
    mutationFn: async (files: File[]) => {
      const result = [];
      for (const file of files)
        result.push(
          await api<AssetResponse>(
            `/api/assets?filename=${encodeURIComponent(file.name)}${collectionId.value ? `&collection_id=${encodeURIComponent(collectionId.value)}` : ""}`,
            {
              method: "POST",
              body: file,
              headers: { "Content-Type": file.type },
            },
          ),
        );
      return result.map(mapAsset);
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ["assets"] }),
  });
}
