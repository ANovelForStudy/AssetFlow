import z from "zod";

export const uploadSchema = z.object({
  files: z.array(z.custom<File>((value) => typeof File !== "undefined" && value instanceof File, "Expected a file")).min(1, "Choose at least one file").max(10, "Upload up to 10 files at a time"),
});

export const assetSchema = z.object({
  id: z.string().uuid(),
  name: z.string().min(1),
  type: z.enum(["image", "document"]),
  mimeType: z.string(),
  size: z.number().positive(),
  owner: z.string(),
  createdAt: z.string().datetime(),
  status: z.enum(["ready", "processing", "failed"]),
  preview: z.string(),
  dimensions: z.string().optional(),
});
