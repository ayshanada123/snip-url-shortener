import { useState } from "react";

const label = (iso) => new Date(`${iso}T00:00`).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export default function Chart({ days }) {
  const [active, setActive] = useState(null);
  const max = Math.max(...days.map((d) => d.clicks), 1);
  const shown = days[active] ?? days[days.length - 1];

  return (
    <figure>
      <figcaption className="mb-3 text-sm text-muted">
        <strong className="text-ink">{label(shown.date)}</strong> · {shown.clicks} {shown.clicks === 1 ? "click" : "clicks"}
      </figcaption>
      <div className="relative flex h-48 items-end gap-px border-b border-line sm:gap-1" onMouseLeave={() => setActive(null)}>
        <span className="pointer-events-none absolute top-0 right-0 text-xs text-muted">peak {max}</span>
        {days.map((d, i) => (
          <button key={d.date} type="button" aria-label={`${label(d.date)}: ${d.clicks} clicks`}
            className="group flex h-full min-w-0 flex-1 items-end pt-5"
            onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)} onClick={() => setActive(i)}>
            <span className={`block w-full rounded-t transition-all duration-500 ${shown === d ? "bg-brand-dark" : "bg-brand/60 group-hover:bg-brand"}`}
              style={{ height: d.clicks ? `${Math.max((d.clicks / max) * 100, 3)}%` : "2px" }} />
          </button>
        ))}
      </div>
      <div className="mt-2 flex justify-between text-xs text-muted">
        <span>{label(days[0].date)}</span>
        <span>Today</span>
      </div>
    </figure>
  );
}
