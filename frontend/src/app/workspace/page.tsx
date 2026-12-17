import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { groups } from "@/components/layout/navigation";

export default function Directory() {
  return (
    <>
      <h1>Workspace directory</h1>
      <p>
        Open your financial dashboard and planning tools. Future destinations
        show a preview.
      </p>
      <div className="directory-grid">
        {groups.map(({ title, icon: Icon, items }) => (
          <section key={title}>
            <h2>
              <Icon size={21} aria-hidden="true" />
              {title}
            </h2>
            <ul>
              {items.map((item) => (
                <li key={item.href}>
                  <Link href={item.href}>
                    {item.label}
                    <ArrowUpRight size={15} aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </>
  );
}
