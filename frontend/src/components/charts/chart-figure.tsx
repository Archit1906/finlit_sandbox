import { useId, type ReactNode } from "react";
export function ChartFigure({
  title,
  summary,
  source,
  plot,
  table,
}: {
  title: string;
  summary: string;
  source: string;
  plot: ReactNode;
  table: ReactNode;
}) {
  const id = useId();
  return (
    <figure aria-labelledby={id} className="chart-figure">
      <figcaption>
        <strong id={id}>{title}</strong>
        <p>{summary}</p>
        <small>{source}</small>
      </figcaption>
      <div aria-hidden="true">{plot}</div>
      <details>
        <summary>View data table</summary>
        {table}
      </details>
    </figure>
  );
}
