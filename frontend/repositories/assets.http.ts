import type { Asset } from "~/types/asset";
export interface AssetResponse {
  id: string;
  current_version_id?: string | null;
  deleted_at?: string | null;
  purge_after?: string | null;
  owner_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  status: Asset["status"];
  created_at: string;
  preview_object_key: string | null;
  processing_error: string | null;
}
export function mapAsset(value: AssetResponse): Asset {
  return {
    id: value.id,
    versionId: value.current_version_id ?? undefined,
    name: value.original_filename,
    mimeType: value.content_type,
    type: value.content_type.startsWith("image/") ? "image" : "document",
    size: value.size_bytes,
    status: value.status,
    owner: "Your workspace",
    createdAt: value.created_at,
    preview: "",
  };
}
