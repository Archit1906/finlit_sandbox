import { notFound, redirect } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { destinations, groups } from "@/components/layout/navigation";

type Props = { params: Promise<{ destination: string[] }> };
export const dynamicParams = false;
export function generateStaticParams() {
  return destinations.map((item) => ({
    destination: item.preview.split("/").slice(2),
  }));
}
async function resolveDestination({ params }: Props) {
  const { destination } = await params;
  return (
    destinations.find(
      (item) => item.preview === `/workspace/${destination.join("/")}`,
    ) ?? notFound()
  );
}
export async function generateMetadata(props: Props) {
  return { title: (await resolveDestination(props)).label };
}
export default async function DestinationPreview(props: Props) {
  const current = await resolveDestination(props);
  if (current.preview !== current.href) redirect(current.href);
  const group = groups.find((group) => group.title === current.group);
  return (
    <>
      <h1>{current.label}</h1>
      <p>
        This is a navigation preview. {current.label} is planned for a later
        phase.
      </p>
      <section className="related-links">
        <h2>Also in {current.group}</h2>
        <ul>
          {group?.items
            .filter((item) => item.href !== current.href)
            .map((item) => (
              <li key={item.href}>
                <Link href={item.href}>{item.label}</Link>
              </li>
            ))}
        </ul>
      </section>
      <Link className="directory-return" href="/workspace">
        <ArrowLeft size={16} aria-hidden="true" />
        All destinations
      </Link>
    </>
  );
}
