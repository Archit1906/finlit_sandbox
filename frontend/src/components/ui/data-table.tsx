import type { ReactNode } from "react";

type Column<T> = {
  key: string;
  heading: string;
  numeric?: boolean;
  render: (row: T) => ReactNode;
};
export function DataTable<T>({
  caption,
  columns,
  rows,
  rowKey,
  compact = false,
}: {
  caption: string;
  columns: readonly Column<T>[];
  rows: readonly T[];
  rowKey: (row: T) => string;
  compact?: boolean;
}) {
  return (
    // biome-ignore lint/a11y/noNoninteractiveTabindex: Horizontal tables must scroll with the keyboard.
    <section className="table-scroll" aria-label={caption} tabIndex={0}>
      <table className={compact ? "data-table compact" : "data-table"}>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {columns.map((c) => (
              <th
                scope="col"
                key={c.key}
                className={c.numeric ? "number-cell" : undefined}
              >
                {c.heading}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={rowKey(r)}>
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={c.numeric ? "number-cell" : undefined}
                >
                  {c.render(r)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
