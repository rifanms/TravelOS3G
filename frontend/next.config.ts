import type { NextConfig } from "next";

// Mode standalone hanya dipakai Docker (Dockerfile menyalin
// `.next/standalone`). Hosting biasa (Vercel/Render/VPS) memakai
// `next start`, yang GAGAL bila output dipaksa standalone.
// Aktifkan saat build Docker: NEXT_OUTPUT=standalone.
const nextConfig: NextConfig = {
  ...(process.env.NEXT_OUTPUT === "standalone" ? { output: "standalone" as const } : {}),
};

export default nextConfig;
