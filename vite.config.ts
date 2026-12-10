import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 3000,
    strictPort: true,
    // Set per process, so no host name is committed to the repo.
    allowedHosts: (process.env.__VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS ?? "")
      .split(",")
      .filter(Boolean),
  },
});
