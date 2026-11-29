import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" keeps asset paths relative so the build works from the CloudFront root.
export default defineConfig({
  base: "./",
  plugins: [react()],
});
