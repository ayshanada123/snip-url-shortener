import { useRef, useState } from "react";
import { api } from "../api.js";
import { Link } from "../App.jsx";
import { CopyButton, short } from "./shared.jsx";

export default function CreateForm({ onCreated }) {
  const [url, setUrl] = useState("");
  const [alias, setAlias] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [created, setCreated] = useState(null);
  const input = useRef(null);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const link = await api("/links", { method: "POST", body: JSON.stringify({ url, alias: alias || null }) });
      setCreated(link);
      setUrl("");
      setAlias("");
      onCreated();
      input.current.focus();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card p-4 shadow-sm sm:p-6">
      <form onSubmit={submit} noValidate>
        <label htmlFor="url" className="text-sm font-semibold">Long URL</label>
        <input id="url" ref={input} autoFocus inputMode="url" className="field mt-1.5" placeholder="https://example.com/a/very/long/address"
          value={url} onChange={(e) => setUrl(e.target.value)} aria-invalid={error?.field === "url"} />
        <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label htmlFor="alias" className="text-sm font-semibold">
              Custom code <span className="font-normal text-muted">(optional)</span>
            </label>
            <input id="alias" className="field mt-1.5" placeholder="my-launch" maxLength={32} autoCapitalize="none"
              value={alias} onChange={(e) => setAlias(e.target.value)} aria-invalid={error?.field === "alias"} />
          </div>
          <button className="btn-primary py-3.5 sm:px-7" disabled={busy}>{busy ? "Shortening…" : "Shorten link"}</button>
        </div>
        {error && <p role="alert" className="mt-3 text-sm font-medium text-danger">{error.message}</p>}
      </form>

      {created && (
        <div role="status" className="mt-4 flex flex-col gap-3 rounded-xl bg-brand-soft p-4 sm:flex-row sm:items-center">
          <div className="min-w-0 flex-1">
            <p className="text-xs font-semibold uppercase tracking-wide text-brand-dark">Your short link is ready</p>
            <a href={created.short_url} target="_blank" rel="noreferrer" className="block truncate text-lg font-bold hover:underline">
              {short(created.short_url)}
            </a>
          </div>
          <div className="flex gap-2">
            <CopyButton text={created.short_url} className="btn-primary" />
            <Link to={`/links/${created.code}`} className="btn-ghost">Analytics</Link>
          </div>
        </div>
      )}
    </section>
  );
}
