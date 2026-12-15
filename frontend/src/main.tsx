import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Layers, LayoutDashboard, Package, Sparkles, RefreshCw } from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "./index.css";
import { api } from "./api";
import { Dashboard } from "./components/Dashboard";
import { Inventory } from "./components/Inventory";
import { Assistant } from "./components/Assistant";

const pages = [
  { name: "Dashboard", icon: LayoutDashboard, text: "An overview of your inventory and stock levels." },
  { name: "Inventory", icon: Package, text: "Browse products, variants and stock levels." },
  { name: "AI Assistant", icon: Sparkles, text: "Query and manage your inventory in natural language." },
];

function App() {
  const [page, show] = useState(0);
  const [filter, setFilter] = useState("");
  const [data, setData] = useState<Awaited<ReturnType<typeof api.snapshot>>>();
  const [loading, load] = useState(true);
  const [error, fail] = useState(false);
  const latest = useRef(0);
  async function refresh() {
    const id = ++latest.current;
    load(true);
    try {
      const snapshot = await api.snapshot();
      if (id === latest.current) {
        setData(snapshot);
        fail(false);
      }
    } catch {
      if (id === latest.current) fail(true);
    } finally {
      if (id === latest.current) load(false);
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  return (
    <>
      <header>
        <div className="shell flex flex-wrap items-center justify-between">
          <div className="brand">
            <span className="logo">
              <Layers size={23} />
            </span>
            Stockroom
          </div>
          <nav>
            {pages.map(({ name, icon: Icon }, i) => (
              <button
                key={name}
                aria-current={page === i ? "page" : undefined}
                onClick={() => {
                  setFilter("");
                  show(i);
                }}
              >
                <Icon size={17} />
                {name}
              </button>
            ))}
          </nav>
          <span className="connection">
            <span className={"dot " + (error ? "out_of_stock" : loading ? "low_stock" : "in_stock")} />
            {error ? "Sync failed" : loading ? "Syncing" : "Connected"}
          </span>
        </div>
      </header>
      <main className="shell">
        <div className="mb-7 flex items-center justify-between gap-3">
          <div>
            <h1>{pages[page].name}</h1>
            <p className="mt-1 text-slate-500">{pages[page].text}</p>
          </div>
          <button aria-label="Refresh inventory" className="btn" disabled={loading} onClick={refresh}>
            <RefreshCw className={loading ? "animate-spin" : ""} size={16} />
            <span className="max-sm:hidden">Refresh</span>
          </button>
        </div>
        {error && (
          <p role="alert" className="mb-5 rounded-lg bg-red-50 p-4 text-red-800">
            Inventory sync failed. {data ? "Showing the last successful snapshot." : ""} Use Refresh to
            reconnect.
          </p>
        )}
        {!data && loading && page !== 2 && (
          <p role="status" className="panel p-10 text-center">
            Loading inventory…
          </p>
        )}
        {data && page === 0 && (
          <Dashboard
            {...data}
            open={(status) => {
              setFilter(status);
              show(1);
            }}
          />
        )}
        {data && page === 1 && <Inventory {...data} initial={filter} />}
        <div hidden={page !== 2}>
          <Assistant refresh={refresh} />
        </div>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
