import { useMutation, useQuery, useQueryClient } from "@tanstack/vue-query";
import { mockAssetsRepository } from "~/repositories/assets.repository";

export function useAssets(search: Ref<string>) {
  return useQuery({ queryKey: ["assets", search], queryFn: () => mockAssetsRepository.list(search.value) });
}

export function useUploadAssets() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (files: File[]) => mockAssetsRepository.upload(files),
    onSuccess: () => client.invalidateQueries({ queryKey: ["assets"] }),
  });
}
