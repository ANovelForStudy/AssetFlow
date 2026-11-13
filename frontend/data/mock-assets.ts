import type { Asset } from "~/types/asset";

export const mockAssets: Asset[] = [
  { id: "e5e8ed4e-7ee7-4517-aee9-9f81884d0a01", name: "brand-illustration.png", type: "image", mimeType: "image/png", size: 2840000, owner: "Alex Morgan", createdAt: "2026-11-10T08:30:00.000Z", status: "ready", preview: "https://images.unsplash.com/photo-1558655146-d09347e92766?auto=format&fit=crop&w=800&q=80", dimensions: "2400 × 1600 px" },
  { id: "ac9119e4-b3a0-4bbf-a0fc-a89b6b828102", name: "Q4-product-brief.pdf", type: "document", mimeType: "application/pdf", size: 912000, owner: "Alex Morgan", createdAt: "2026-11-09T12:00:00.000Z", status: "ready", preview: "PDF", dimensions: "14 pages" },
  { id: "c4e5d1d3-a5f8-4f24-aeed-3fbe8a836103", name: "workspace-photo.jpg", type: "image", mimeType: "image/jpeg", size: 4100000, owner: "Alex Morgan", createdAt: "2026-11-09T09:15:00.000Z", status: "processing", preview: "https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&fit=crop&w=800&q=80", dimensions: "4032 × 3024 px" },
  { id: "e0f62175-5f3b-4a61-b2ac-52c2e2ca7104", name: "campaign-cover.jpg", type: "image", mimeType: "image/jpeg", size: 1960000, owner: "Mia Chen", createdAt: "2026-11-07T15:45:00.000Z", status: "ready", preview: "https://images.unsplash.com/photo-1545235617-9465d2a55698?auto=format&fit=crop&w=800&q=80", dimensions: "1920 × 1080 px" },
  { id: "ab5ad634-4487-48ea-8b59-fbdb85919805", name: "legal-review.pdf", type: "document", mimeType: "application/pdf", size: 641000, owner: "Mia Chen", createdAt: "2026-11-06T13:20:00.000Z", status: "failed", preview: "PDF", dimensions: "8 pages" }
];
