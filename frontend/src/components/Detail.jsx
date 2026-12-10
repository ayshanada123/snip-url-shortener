import { useState } from "react";
import { api } from "../api.js";
import { Link, Missing } from "../App.jsx";
import { useApi } from "../hooks.js";
import Chart from "./Chart.jsx";
import { CopyButton, ErrorState, short } from "./shared.jsx";

const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;

export default function Detail({ code }) {
  const [range, setRange] = useState(14);
  const { data, error, reload } = useApi(`/links/${code}?days=${range}&tz=${encodeURIComponent(tz)}`);

  if (error?.status === 404) return <Missing />;
  if (!data && error) return <ErrorState message={error.message} onRetry={reload} />;

  const link = data?.link;
  const inRange = data?.days.reduce((sum, d) => sum + d.clicks, 0);

  return (
    <>
      <Link to="/" className="text-sm font-semibold text-brand hover:underline">← All links</Link>
      {!data ? (
        <div aria-label="Loading analytics" className="mt-4 space-y-3">
          <div className="skeleton h-36" />
          <div className="skeleton h-72" />
        </div>
      ) : (
        <>
          <section className="card mt-3 p-5">
            {link.meta_status === "pending" ? (
              <div className="skeleton h-7 w-2/3" aria-label="Writing title and summary" />
            ) : (
              <h1 className="text-2xl font-bold break-words">{link.title || short(link.short_url)}</h1>
            )}
            {link.summary && <p className="mt-1 text-muted">{link.summary}</p>}
            {link.meta_source === "ai" && <p className="mt-1 text-xs text-muted">Title and summary written by AI</p>}
            {link.meta_status === "failed" && (
              <p className="mt-2 text-sm text-muted">
                Couldn't read this page's title.{" "}
                <button className="cursor-pointer font-semibold text-brand underline"
                  onClick={() => api(`/links/${code}/summary`, { method: "POST" }).then(reload, reload)}>
                  Try again
                </button>
              </p>
            )}
            <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
              <a href={link.short_url} target="_blank" rel="noreferrer" className="min-w-0 flex-1 truncate font-bold text-brand hover:underline">
                {short(link.short_url)}
              </a>
              <CopyButton text={link.short_url} className="btn-primary" />
            </div>
            <p className="mt-2 text-xs break-all text-muted">Goes to {link.url}</p>
          </section>

          <div className="mt-3 grid grid-cols-2 gap-3">
            <Stat name="All-time clicks" value={link.clicks} />
            <Stat name={`Last ${range} days`} value={inRange} />
          </div>

          <section className="card mt-3 p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-bold">Clicks per day</h2>
              <div role="group" aria-label="Date range" className="flex gap-1">
                {[7, 14, 30].map((n) => (
                  <button key={n} onClick={() => setRange(n)} aria-pressed={range === n}
                    className="cursor-pointer rounded-lg px-3 py-1.5 text-sm font-semibold text-muted aria-pressed:bg-brand-soft aria-pressed:text-brand-dark">
                    {n}d
                  </button>
                ))}
              </div>
            </div>
            <p className="mb-4 rounded-xl bg-brand-soft p-3 text-sm font-medium">{data.insight}</p>
            <Chart days={data.days} />
          </section>
        </>
      )}
    </>
  );
}

function Stat({ name, value }) {
  return (
    <div className="card p-4">
      <p className="text-sm text-muted">{name}</p>
      <p className="text-3xl font-extrabold tabular-nums">{value.toLocaleString()}</p>
    </div>
  );
}
