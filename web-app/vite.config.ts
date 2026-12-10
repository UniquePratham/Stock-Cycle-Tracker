import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import { viteSingleFile } from "vite-plugin-singlefile";
import { copyFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";

// Rio serves the bundle from `src/stock_cycle_tracker/ui/assets/app.html`, not
// from `web-app/dist`. Copying it here is what makes `npm run build` actually
// change what the app serves; without it the build succeeds, the dist is fresh,
// and the running app keeps serving the previous bundle.
function publishToAssets(): Plugin {
  return {
    name: "publish-to-assets",
    closeBundle() {
      const target = resolve(__dirname, "backend/src/stock_cycle_tracker/ui/assets");
      mkdirSync(target, { recursive: true });
      copyFileSync(resolve(__dirname, "dist/index.html"), resolve(target, "app.html"));
      this.info("copied dist/index.html -> ui/assets/app.html");
    },
  };
}

// The bundle is inlined into one HTML file so Rio can serve it as a single
// asset. Rio's asset host serves files, not directories, so a multi-file build
// would need every chunk registered separately.
export default defineConfig({
  plugins: [react(), viteSingleFile(), publishToAssets()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
    cssCodeSplit: false,
    assetsInlineLimit: 100_000_000,
    chunkSizeWarningLimit: 4000,
  },
});
