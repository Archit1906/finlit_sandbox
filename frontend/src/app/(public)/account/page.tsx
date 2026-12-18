import { redirect } from "next/navigation";
import { signedIn } from "@/features/auth/entry";
import { Account } from "@/features/auth/account";

export const metadata = { title: "Account" };
export default async function AccountPage() {
  const active = await signedIn();
  if (active === false) redirect("/login");
  return (
    <section className="public-wrap reading">
      <h1>Your account</h1>
      {active === null ? (
        <p role="alert">Account verification unavailable. Try again shortly.</p>
      ) : (
        <Account />
      )}
    </section>
  );
}
