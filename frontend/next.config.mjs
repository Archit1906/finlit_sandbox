const api =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";
export default {
  async rewrites() {
    return [
      {
        source: "/api/planning/summary",
        destination: `${api.replace(/\/$/, "")}/planning/summary`,
      },
    ];
  },
};
