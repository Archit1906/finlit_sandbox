const api =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
export default {
  logging: false,
  async rewrites() {
    return [
      {
        source: "/api/account/:path*",
        destination: `${api.replace(/\/$/, "")}/account/:path*`,
      },
      {
        source: "/api/education/:path*",
        destination: `${api.replace(/\/$/, "")}/education/:path*`,
      },
      { source: "/api/lab", destination: `${api.replace(/\/$/, "")}/lab` },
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
