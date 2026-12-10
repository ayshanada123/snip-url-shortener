import { useState } from "react";

async function copyText(text) {
  if (navigator.clipboard) return navigator.clipboard.writeText(text);
  // The clipboard API needs HTTPS; this covers plain HTTP, e.g. testing on a phone over Wi-Fi.
  const area = document.body.appendChild(Object.assign(document.createElement("textarea"), { value: text }));
  area.select();
  const ok = document.execCommand("copy");
  area.remove();
  if (!ok) throw new Error("copy failed");
}

export function CopyButton({ text, className = "btn-ghost" }) {
  const [label, setLabel] = useState("Copy");
  const copy = () =>
    copyText(text)
      .then(() => setLabel("Copied ✓"), () => setLabel("Copy failed"))
      .then(() => setTimeout(() => setLabel("Copy"), 1600));
  return (
    <button type="button" onClick={copy} className={`${className} min-w-24`} aria-live="polite">
      {label}
    </button>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div role="alert" className="card border-danger/30 p-8 text-center">
      <p className="font-semibold text-danger">{message}</p>
      <button onClick={onRetry} className="btn-ghost mt-4">Try again</button>
    </div>
  );
}

export const short = (url) => url.replace(/^https?:\/\//, "");
