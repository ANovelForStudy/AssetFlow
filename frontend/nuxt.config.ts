import tailwindcss from "@tailwindcss/vite";

export default defineNuxtConfig({
  ssr: false,
  srcDir: ".",
  compatibilityDate: "2025-07-15",
  devtools: { enabled: false },
  css: ["~/assets/css/main.css"],
  modules: [
    "@nuxtjs/i18n",
    "@nuxtjs/color-mode",
    "@vueuse/nuxt",
    "shadcn-nuxt",
  ],
  vite: {
    plugins: [tailwindcss()],
    // Zod 3 is CommonJS. Bundling it avoids Bun's SSR named-export interop edge case.
    ssr: { noExternal: ["zod", "vee-validate", "@vee-validate/zod"] },
    optimizeDeps: {
      include: [
        "zod",
        "vee-validate",
        "@vee-validate/zod",
        "@tanstack/vue-query",
      ],
    },
  },
  colorMode: {
    classSuffix: "",
    preference: "light",
    fallback: "light",
  },
  i18n: {
    defaultLocale: "en",
    strategy: "no_prefix",
    langDir: "locales",
    locales: [
      { code: "en", language: "en-US", name: "English", file: "en.json" },
    ],
  },
  runtimeConfig: {
    public: {
      apiBaseUrl: "",
    },
  },
  typescript: { strict: true },
});
