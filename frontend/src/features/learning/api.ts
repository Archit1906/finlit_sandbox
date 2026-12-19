import { get, post } from "@/lib/api";
type Request =
  | ["life"]
  | [
      "education/answer",
      { question: string; choice: number; version: string; request_id: string },
    ]
  | ["education/calculate", Record<string, FormDataEntryValue>]
  | [
      "education/mentor",
      { run_id: string | null; question?: string; level?: string },
    ];
export function read<T>(...[path, data]: Request): Promise<T> {
  return data ? post<T>(path, data) : get<T>(path);
}
