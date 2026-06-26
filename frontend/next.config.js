/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // 'standalone' produces a minimal server.js used by the Docker image.
  // For local dev (`npm run dev`) this setting has no effect.
  output: process.env.DOCKER_BUILD ? "standalone" : undefined,
};

module.exports = nextConfig;
