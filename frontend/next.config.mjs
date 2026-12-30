const api =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
export default {
  logging: false,
  async redirects() {
    return [
      {
        source: "/workspace/markets/crypto/:path*",
        destination: "/markets/stocks",
        permanent: false,
      },
      {
        source: "/workspace/intelligence/lab/:path*",
        destination: "/intelligence/health",
        permanent: false,
      },
    ];
  },
  async rewrites() {
    return [
      {
        source: "/api/catalogue/:path*",
        destination: `${api.replace(/\/$/, "")}/catalogue/:path*`,
      },
      {
        source: "/api/account/:path*",
        destination: `${api.replace(/\/$/, "")}/account/:path*`,
      },
      {
        source: "/api/education/:path*",
        destination: `${api.replace(/\/$/, "")}/education/:path*`,
      },
      {
        source: "/api/markets/:market",
        destination: `${api.replace(/\/$/, "")}/markets/:market`,
      },
      {
        source: "/api/life/:path*",
        destination: `${api.replace(/\/$/, "")}/life/:path*`,
      },
      {
        source: "/api/planning/summary",
        destination: `${api.replace(/\/$/, "")}/planning/summary`,
      },
    ];
  },
};
