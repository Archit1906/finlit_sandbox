import { Entry } from "@/features/auth/entry";
import { Suspense } from "react";
import { SetupFlow } from "@/features/public/setup-flow";
export const metadata = { title: "Create a practice profile" };
export default function Register() {
  return (
    <>
      <Suspense fallback={<p role="status">Checking account…</p>}>
        <Entry register />
      </Suspense>
      <SetupFlow register />
    </>
  );
}
