import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/vue-query";
import { mapAsset, type AssetResponse } from "~/repositories/assets.http";

export function useAssets(search: Ref<string>) {
  const api = useApi();
  const session = useSession();
  const debouncedSearch = refDebounced(search, 300);
  return useQuery({
    queryKey: [
      "assets",
      computed(() => session.user.value?.id),
      debouncedSearch,
    ],
    enabled: computed(() => session.can("assets:read")),
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const assets = await api<AssetResponse[]>(
        `/api/assets?limit=100&query=${encodeURIComponent(debouncedSearch.value)}`,
      );
      return assets.map(mapAsset);
    },
    refetchInterval: 3_000,
  });
}

export function useUploadAssets() {
  const client = useQueryClient();
  const api = useApi();
  return useMutation({
    mutationFn: async (files: File[]) => {
      const result = [];
      for (const file of files)
        result.push(
          await api<AssetResponse>(
            `/api/assets?filename=${encodeURIComponent(file.name)}`,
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
