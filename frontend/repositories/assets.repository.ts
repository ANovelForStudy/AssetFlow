import { mockAssets } from "~/data/mock-assets";
import type { Asset } from "~/types/asset";

export interface AssetsRepository {
  list(search?: string): Promise<Asset[]>;
  getById(id: string): Promise<Asset | undefined>;
  upload(files: File[]): Promise<Asset[]>;
}

const wait = () => new Promise((resolve) => setTimeout(resolve, 350));

export const mockAssetsRepository: AssetsRepository = {
  async list(search = "") {
    await wait();
    const query = search.trim().toLowerCase();
    return query ? mockAssets.filter((asset) => asset.name.toLowerCase().includes(query)) : mockAssets;
  },
  async getById(id) { await wait(); return mockAssets.find((asset) => asset.id === id); },
  async upload(files) {
    await wait();
    return files.map((file, index) => ({
      id: crypto.randomUUID(), name: file.name, type: file.type === "application/pdf" ? "document" : "image",
      mimeType: file.type, size: file.size, owner: "Alex Morgan", createdAt: new Date().toISOString(),
      status: "processing", preview: file.type === "application/pdf" ? "PDF" : "", dimensions: undefined,
    } satisfies Asset));
  },
};
