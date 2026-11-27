import type { AssetStatus } from "~/types/asset";

export interface Version {
  id: string;
  number: number;
  uploader_id: string;
  uploader_name: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
  status: AssetStatus;
  processing_error: string | null;
}
