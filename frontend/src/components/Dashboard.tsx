import { ArrowRight, Boxes, CircleAlert, CircleX, IndianRupee, Package } from "lucide-react";
import { money, type Product, type Summary } from "../api";
import { labels, ProductTable } from "./Inventory";

export function Dashboard({
  rows,
  summary: s,
  open,
}: {
  rows: Product[];
  summary: Summary;
  open: (status: string) => void;
}) {
  const metrics = [
    {
      title: "Inventory value",
      value: money(s.inventory_value_paise),
      Icon: IndianRupee,
      color: "value",
      filter: "",
    },
    { title: "Total products", value: s.products, Icon: Package, color: "blue", filter: "" },
    { title: "Total stock units", value: s.units, Icon: Boxes, color: "green", filter: "" },
    { title: "Low stock", value: s.low_stock, Icon: CircleAlert, color: "amber", filter: "low_stock" },
    {
      title: "Out of stock",
      value: s.out_of_stock,
      Icon: CircleX,
      color: "red",
      filter: "out_of_stock",
    },
  ];
  const alerts = rows.filter((r) => r.status !== "in_stock").sort((a, b) => a.quantity - b.quantity);
  const good = (100 * s.in_stock) / (s.variants || 1),
    available = (100 * s.available) / (s.variants || 1);
  return (
    <>
      <div className="metrics">
        {metrics.map(({ title, value, Icon, color, filter }) => (
          <button key={title} onClick={() => open(filter)} className={"panel metric " + color}>
            <span className="flex items-center gap-2">
              <i>
                <Icon size={18} />
              </i>
              {title}
            </span>
            <strong>{value.toLocaleString("en-IN")}</strong>
          </button>
        ))}
      </div>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[minmax(0,2.15fr)_minmax(290px,1fr)]">
        <section className="panel">
          <div className="panelHead">
            <h2>
              Stock alerts <small>{alerts.length}</small>
            </h2>
            <button className="link flex items-center gap-2" onClick={() => open("alerts")}>
              View all <ArrowRight size={15} />
            </button>
          </div>
          {alerts.length ? (
            <ProductTable compact rows={alerts.slice(0, 6)} />
          ) : (
            <p className="p-6">No stock alerts</p>
          )}
        </section>
        <section className="panel">
          <div className="panelHead">
            <h2>Stock distribution</h2>
          </div>
          <div
            className="ringChart"
            style={{
              background: s.variants
                ? "conic-gradient(#0d9982 " + good + "%,#f3ac34 0 " + available + "%,#ef6464 0)"
                : "#edf1f5",
            }}
          >
            <div>
              <strong>{s.variants}</strong>Variants
            </div>
          </div>
          <div className="px-6 pb-4">
            {(Object.keys(labels) as (keyof typeof labels)[]).map((key) => (
              <button key={key} className="legend" onClick={() => open(key)}>
                <span className={"dot " + key} />
                {labels[key]}
                <b className="ml-auto">{s[key]}</b>
                <span className="w-12 text-right text-slate-500">
                  {Math.round((s[key] * 100) / (s.variants || 1))}%
                </span>
              </button>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
