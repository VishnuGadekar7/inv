import { useState } from "react";
import { Search, ArrowUpDown, PackageOpen } from "lucide-react";
import { money, type Product, type Category } from "../api";

export const labels = { in_stock: "In stock", low_stock: "Low stock", out_of_stock: "Out of stock" };

export function ProductTable({ rows, compact = false }: { rows: Product[]; compact?: boolean }) {
  if (!rows.length)
    return (
      <div className="grid justify-items-center gap-3 p-10 text-slate-500">
        <PackageOpen />
        No matching products
      </div>
    );
  return (
    <div className="overflow-x-auto">
      <table className={compact ? "compact" : undefined}>
        <thead>
          <tr>
            <th>Product</th>
            {!compact && (
              <>
                <th>Category</th>
                <th>Variant</th>
              </>
            )}
            <th>SKU</th>
            {!compact && <th>Price</th>}
            <th>Quantity</th>
            {!compact && <th>Reorder level</th>}
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.variant_id}>
              <td className="font-medium text-slate-900">{row.product_name}</td>
              {!compact && (
                <>
                  <td>{row.category_name}</td>
                  <td>{row.variant_name}</td>
                </>
              )}
              <td>
                <code>{row.sku}</code>
              </td>
              {!compact && <td>{money(row.price_paise)}</td>}
              <td>{row.quantity}</td>
              {!compact && <td>{row.reorder_level}</td>}
              <td>
                <span className={"badge " + row.status}>{labels[row.status]}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Inventory({
  rows,
  categories,
  initial,
}: {
  rows: Product[];
  categories: Category[];
  initial: string;
}) {
  const [query, search] = useState("");
  const [category, choose] = useState("");
  const [status, filter] = useState(initial);
  const [sorted, sort] = useState(false);
  const matches = rows.filter(
    (r) =>
      [r.product_name, r.sku, r.variant_name, r.category_name].some((v) =>
        v.toLowerCase().includes(query.trim().toLowerCase()),
      ) &&
      (!category || r.category_name === category) &&
      (!status ||
        (status === "available"
          ? r.quantity > 0
          : status === "alerts"
            ? r.status !== "in_stock"
            : status === r.status)),
  );
  if (sorted) matches.sort((a, b) => a.quantity - b.quantity);
  return (
    <section className="panel">
      <div className="flex flex-wrap gap-3 p-5">
        <label className="field flex flex-1 items-center gap-2 min-w-52">
          <Search size={17} />
          <input
            aria-label="Search inventory"
            className="min-w-0 w-full outline-none"
            placeholder="Search products or SKU…"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <select
          aria-label="Category"
          className="field"
          value={category}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.category_id}>{c.category_name}</option>
          ))}
        </select>
        <select
          aria-label="Stock status"
          className="field"
          value={status}
          onChange={(e) => filter(e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="available">Available</option>
          <option value="alerts">Stock alerts</option>
          {Object.entries(labels).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
        <button className="btn" aria-pressed={sorted} onClick={() => sort(!sorted)}>
          <ArrowUpDown size={15} />
          Lowest quantity
        </button>
      </div>
      <ProductTable rows={matches} />
      <footer className="border-t border-slate-100 px-5 py-4 text-slate-500">
        {matches.length} of {rows.length} variants
        {(query || category || status || sorted) && (
          <button
            className="link ml-5"
            onClick={() => {
              search("");
              choose("");
              filter("");
              sort(false);
            }}
          >
            Clear filters
          </button>
        )}
      </footer>
    </section>
  );
}
