export interface Category {
  category_id: number;
  category_name: string;
}
export type Status = "low_stock" | "out_of_stock" | "in_stock";
export interface Product extends Category {
  product_id: number;
  product_name: string;
  description: string | null;
  variant_id: number;
  sku: string;
  variant_name: string;
  price_paise: number;
  quantity: number;
  reorder_level: number;
  status: Status;
}
export interface Summary extends Record<Status, number> {
  products: number;
  units: number;
  variants: number;
  available: number;
  inventory_value_paise: number;
}
type Result =
  | Product
  | { variants: Product[] }
  | Summary
  | (Product & { previous_quantity: number; updated_quantity: number })
  | { error: string };
export interface Execution {
  name: string;
  duration_ms: number;
  status: "success" | "error" | "uncertain" | "rejected";
  result: Result;
}
export interface Reply {
  response: string;
  status: "success" | "error" | "partial" | "uncertain";
  duration_ms: number;
  tool_names: string[];
  tool_results: Execution[];
}
export interface Message {
  role: "user" | "assistant";
  content: string;
}

async function request<T>(path: string, body?: object): Promise<T> {
  const response = await fetch(
    (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000") + "/api/" + path,
    {
      signal: AbortSignal.timeout(body ? 125000 : 15000),
      ...(body && {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      }),
    },
  );
  if (response.status === 422) throw new RangeError("Invalid input");
  if (!response.ok) throw new Error("Request failed");
  return response.json();
}

export const api = {
  async snapshot() {
    const [rows, summary, categories] = await Promise.all([
      request<Product[]>("inventory"),
      request<Summary>("inventory/summary"),
      request<Category[]>("categories"),
    ]);
    if (!Array.isArray(rows) || !Array.isArray(categories) || !Number.isInteger(summary?.variants))
      throw new Error("Invalid inventory response");
    return { rows, summary, categories };
  },
  async chat(message: string, history: Message[]) {
    const reply = await request<Reply>("chat", { message, history: history.slice(-50) });
    if (typeof reply?.response !== "string" || !Array.isArray(reply.tool_results) ||
        reply.tool_results.some(t => !t?.result || typeof t.result !== "object"))
      throw new Error("Invalid chat response");
    return reply;
  },
};

export const money = (paise: number) =>
  (paise / 100).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: paise % 100 ? 2 : 0,
  });
