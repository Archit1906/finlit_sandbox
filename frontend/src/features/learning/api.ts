import { privateRequest } from "../../lib/private-request";
export async function read<T>(path: string, data?: object): Promise<T> {
  const result = await privateRequest(
    `/api/${path}`,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : { cache: "no-store" },
  );
  if (!result.ok) throw new Error("Unavailable");
  return result.json();
}
