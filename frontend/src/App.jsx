import { useEffect, useState } from "react";
import Detail from "./components/Detail.jsx";
import Home from "./components/Home.jsx";

export function navigate(to) {
  history.pushState(null, "", to);
  dispatchEvent(new PopStateEvent("popstate"));
  scrollTo(0, 0);
}

export function Link({ to, children, ...props }) {
  const onClick = (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    navigate(to);
  };
  return <a href={to} onClick={onClick} {...props}>{children}</a>;
}

export default function App() {
  const [path, setPath] = useState(location.pathname);
  useEffect(() => {
    const sync = () => setPath(location.pathname);
    addEventListener("popstate", sync);
    return () => removeEventListener("popstate", sync);
  }, []);

  const detail = path.match(/^\/links\/([\w-]+)$/);

  return (
    <div className="mx-auto max-w-3xl px-4 pb-16">
      <header className="flex items-center py-5">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold tracking-tight">
          <span className="grid size-8 place-items-center rounded-lg bg-brand text-white" aria-hidden>↗</span>
          Snip
        </Link>
      </header>
      <main>
        {path === "/" ? <Home /> : detail ? <Detail key={detail[1]} code={detail[1]} /> : <Missing />}
      </main>
    </div>
  );
}

export function Missing() {
  return (
    <div className="card p-10 text-center">
      <h1 className="text-2xl font-bold">This link doesn't exist</h1>
      <p className="mt-2 text-muted">Check the spelling. Short codes are case-sensitive.</p>
      <Link to="/" className="btn-primary mt-6">Go to your links</Link>
    </div>
  );
}
