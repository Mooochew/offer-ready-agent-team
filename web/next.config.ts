import path from "node:path";
import type { NextConfig } from "next";

// A local, file-backed tool: every request reads fresh files, so no build-time caching.
// turbopack.root is pinned to web/ so the dev server never watches jobs/ or eval_data/.
const nextConfig: NextConfig = {
  cacheComponents: false,
  turbopack: {
    root: path.join(__dirname),
  },
};

export default nextConfig;
