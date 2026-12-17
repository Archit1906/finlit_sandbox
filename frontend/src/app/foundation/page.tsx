import Link from "next/link";
import { healthUrl } from "@/lib/environment";

export default function FoundationPage() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1>FinLit Sandbox</h1>
      <p>Project foundation</p>
      <a href={healthUrl()}>Open API health check</a>
      <div className="mt-4">
        <Link href="/workspace">Open workspace directory</Link>
      </div>
      <div className="mt-4">
        <Link href="/design-system">Design system reference</Link>
      </div>
    </main>
  );
}
