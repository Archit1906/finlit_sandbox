import { Entry } from "@/features/auth/entry";
import { Suspense } from "react";
import { ProfileList } from "@/features/public/profile-list";
export const metadata = { title: "Log in to practice" };
export default function Login() {
  return (
    <>
      <Suspense fallback={<p role="status">Checking account…</p>}>
        <Entry />
      </Suspense>
      <ProfileList />
    </>
  );
}
