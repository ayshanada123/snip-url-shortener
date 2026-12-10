import { useState } from "react";
import { Link } from "../App.jsx";
import { useApi } from "../hooks.js";
import CreateForm from "./CreateForm.jsx";
import { CopyButton, ErrorState, short } from "./shared.jsx";

export default function Home() {
  const [limit, setLimit] = useState(20);
  const [seen, setSeen] = useState(null); // keeps the list on screen while "Load more" fetches
  const { data, error, reload } = useApi(`/links?limit=${limit}`);
  if (data && data !== seen) setSeen(data);
  const list = data || seen;

  return (
    <>
      <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">Short links you can measure.</h1>
      <p className="mt-2 mb-6 text-muted">Paste a long address, share the short one, and watch the clicks.</p>
      <CreateForm onCreated={reload} />

      <div className="mt-10 mb-3 flex items-baseline justify-between">
        <h2 className="text-lg font-bold">Your links</h2>
        {list && <p className="text-sm text-muted">{list.total} links · {list.total_clicks.toLocaleString()} clicks</p>}
      </div>

      {!list && error ? (
        <ErrorState message={error.message} onRetry={reload} />
      ) : !list ? (
        <div aria-label="Loading links" className="space-y-3">
          {[1, 2, 3].map((i) => <div key={i} className="skeleton h-24" />)}
        </div>
      ) : list.total === 0 ? (
        <div className="card border-dashed p-10 text-center">
          <p className="font-semibold">No links yet</p>
          <p className="mt-1 text-sm text-muted">Paste a URL above to create your first one.</p>
        </div>
      ) : (
        <>
          {error && <p role="alert" className="mb-2 text-sm text-danger">Couldn't refresh. Showing the last results.</p>}
          <ul className="space-y-3">
            {list.items.map((link) => <Row key={link.code} link={link} />)}
          </ul>
          {list.items.length < list.total && limit < 100 && (
            <button className="btn-ghost mt-4 w-full" onClick={() => setLimit(limit + 20)}>Load more</button>
          )}
        </>
      )}
    </>
  );
}

function Row({ link }) {
  return (
    <li className="card flex flex-col gap-3 p-4 transition hover:border-brand/50 hover:shadow-sm sm:flex-row sm:items-center">
      <Link to={`/links/${link.code}`} className="min-w-0 flex-1">
        {link.meta_status === "pending" ? (
          <span className="skeleton mb-1 block h-5 w-2/3" aria-label="Fetching page title" />
        ) : (
          <span className="block truncate font-semibold">{link.title || short(link.url)}</span>
        )}
        <span className="block truncate text-sm font-medium text-brand">{short(link.short_url)}</span>
        <span className="block truncate text-xs text-muted">{link.url}</span>
      </Link>
      <div className="flex items-center justify-between gap-4">
        <p className="text-sm text-muted">
          <strong className="mr-1 text-xl text-ink tabular-nums">{link.clicks.toLocaleString()}</strong>
          {link.clicks === 1 ? "click" : "clicks"}
        </p>
        <CopyButton text={link.short_url} />
      </div>
    </li>
  );
}
