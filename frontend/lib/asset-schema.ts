import z from "zod";

export const MAX_UPLOAD_BYTES = 20 * 1_024 * 1_024;
export const SUPPORTED_UPLOAD_TYPES = [
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/gif",
  "application/pdf",
  "text/plain",
];

export const uploadSchema = z.object({
  files: z
    .array(
      z
        .custom<File>(
          (value) => typeof File !== "undefined" && value instanceof File,
          "Expected a file",
        )
        .refine(
          (file) => file.size > 0 && file.size <= MAX_UPLOAD_BYTES,
          "Files must contain between 1 byte and 20 MiB",
        )
        .refine(
          (file) => SUPPORTED_UPLOAD_TYPES.includes(file.type),
          "Unsupported file type",
        ),
    )
    .min(1, "Choose at least one file")
    .max(10, "Upload up to 10 files at a time"),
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
