import { defineConfig } from "cf/config";

export default defineConfig({
  worker: {
    name: "polytypst-press",
    compatibilityDate: "2026-04-01",
    assets: {
      notFoundHandling: "single-page-application",
    },
  },
});
