/** @type {import('next').NextConfig} */
const nextConfig = {
  async redirects() {
    // Zentrale Rechtstexte (kueper-knowledge-graph/registry/legal), veröffentlicht auf kueper.com; keine eigene Kopie.
    return ["impressum", "datenschutz", "nutzungsbedingungen"].map((seite) => ({
      source: `/${seite}`,
      destination: `https://www.kueper.com/${seite}`,
      permanent: false,
    }));
  },
  async rewrites() {
    return {
      beforeFiles: [
        {
          source: "/api/status",
          destination: "/api/status-public",
        },
      ],
    };
  },
};

export default nextConfig;
