export type AssetStatus = "ready" | "processing" | "failed";

export interface Asset {
  id: string;
  versionId?: string;
  name: string;
  type: "image" | "document";
  mimeType: string;
  size: number;
  owner: string;
  createdAt: string;
  status: AssetStatus;
  preview: string;
  dimensions?: string;
}
