import { useEffect, useRef, useState } from "react";
import { ArrowRight, ArrowUp, CircleCheck, Sparkles, Plus, Terminal } from "lucide-react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { api, money, type Execution, type Reply, type Message } from "../api";
import { ProductTable } from "./Inventory";

const prompts = [
  "Show all low-stock or out-of-stock products.",
  "List available products in the Electronics category.",
  "What is the price and stock quantity of SKU LAP-001?",
  "Update the stock quantity of SKU LAP-001 to 25.",
  "Add a Wireless Mouse under Electronics with SKU MOU-101, price ₹799, and stock quantity 50.",
];

function ToolOutput({ tool }: { tool: Execution }) {
  const data = tool.result;
  if (tool.status !== "success" || "error" in data) return null;
  if ("updated_quantity" in data)
    return (
      <div className="confirmation">
        <CircleCheck size={18} />
        Stock updated · {data.sku}
        <b>{data.previous_quantity}</b>
        <ArrowRight size={16} />
        <b>{data.updated_quantity} units</b>
      </div>
    );
  if ("variants" in data && Array.isArray(data.variants))
    return (
      <>
        {tool.name === "create_product" &&
          data.variants.map((v) => (
            <div key={v.sku} className="confirmation">
              <CircleCheck size={18} />
              Created {v.product_name} · {v.sku} · {money(v.price_paise)} · {v.quantity} units
            </div>
          ))}
        <ProductTable rows={data.variants} />
      </>
    );
  if ("sku" in data) return <ProductTable rows={[data]} />;
  return null;
}

function Answer({ reply }: { reply: Reply }) {
  const structured = reply.tool_results.some(
    (t) =>
      t.status === "success" &&
      ("sku" in t.result || Array.isArray("variants" in t.result && t.result.variants)),
  );
  return (
    <div className="answer panel p-5">
      <h3 className="mb-3 flex items-center gap-2 font-semibold text-teal-800">
        <Sparkles size={17} />
        AI Assistant
      </h3>
      {reply.status !== "success" && (
        <p className="mb-2 font-medium text-amber-800">Execution status · {reply.status}</p>
      )}
      <div className="prose">
        <Markdown
          remarkPlugins={[remarkGfm]}
          components={{
            table: structured
              ? () => null
              : ({ children }) => (
                  <div className="overflow-auto">
                    <table>{children}</table>
                  </div>
                ),
            img: () => null,
            a: ({ children }) => <>{children}</>,
          }}
        >
          {reply.response}
        </Markdown>
      </div>
      {reply.tool_results.map((t, i) => (
        <ToolOutput tool={t} key={i} />
      ))}
      <details className="mt-4 text-xs text-slate-600">
        <summary>
          <Terminal className="inline" size={14} /> MCP execution · {reply.status} · {reply.duration_ms}{" "}
          ms total
        </summary>
        {reply.tool_results.length === 0 && <p className="mt-2">No tool calls</p>}
        {reply.tool_results.map((t, i) => (
          <div className="flex flex-wrap gap-3 pt-3" key={i}>
            <code>{t.name}</code>
            <span>{t.status}</span>
            <span>{t.duration_ms} ms</span>
            {"error" in t.result && <span>{t.result.error}</span>}
          </div>
        ))}
      </details>
    </div>
  );
}

type Turn = { question: string; reply?: Reply; failed?: string };

export function Assistant({ refresh }: { refresh: () => void }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const feed = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (feed.current) feed.current.scrollTop = feed.current.scrollHeight;
  }, [turns]);
  async function send() {
    const question = draft.trim();
    if (!question || lock.current) return;
    lock.current = true;
    setBusy(true);
    setDraft("");
    setTurns([...turns, { question }]);
    const history = turns.flatMap<Message>((t) =>
      t.reply
        ? [
            { role: "user", content: t.question },
            { role: "assistant", content: t.reply.response },
          ]
        : [],
    );
    try {
      const reply = await api.chat(question, history);
      setTurns([...turns, { question, reply }]);
      if (
        reply.tool_results.some(
          (t) =>
            ["update_stock", "create_product"].includes(t.name) &&
            ["success", "uncertain"].includes(t.status),
        )
      )
        refresh();
    } catch (error) {
      const invalid = error instanceof RangeError;
      const failed = invalid ? "Invalid message or history. Shorten the message or start a new chat."
        : "Request failed. Check inventory before repeating a change.";
      setTurns([...turns, { question, failed }]);
      if (!invalid) refresh();
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  return (
    <div className="chatLayout">
      <section className="flex min-h-0 min-w-0 flex-col">
        <div ref={feed} aria-live="polite" className="flex-1 space-y-5 overflow-y-auto pb-4">
          {!turns.length && (
            <div className="grid h-full place-content-center justify-items-center gap-3 text-center">
              <div className="logo">
                <Sparkles />
              </div>
              <h2>How can I help with inventory?</h2>
              <p className="text-slate-500">Ask about products, check stock or make changes.</p>
            </div>
          )}
          {turns.map((t, i) => (
            <div key={i} className="space-y-4">
              <p className="ml-auto w-fit max-w-[90%] rounded-2xl rounded-br-sm bg-teal-800 px-4 py-3 text-white wrap-anywhere">
                {t.question}
              </p>
              {t.reply && <Answer reply={t.reply} />}
              {t.failed && (
                <p role="alert" className="text-red-700">
                  {t.failed}
                </p>
              )}
            </div>
          ))}
          {busy && <p className="text-teal-800">Processing your request…</p>}
        </div>
        <form
          className="panel flex items-end gap-2 p-3 focus-within:border-teal-600"
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          <textarea
            ref={input}
            maxLength={8000}
            rows={2}
            aria-label="Message"
            placeholder="Ask about your inventory…"
            className="min-w-0 flex-1 resize-none p-2 outline-none"
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void send();
              }
            }}
          />
          <button className="logo" aria-label="Send message" disabled={busy || !draft.trim()}>
            <ArrowUp />
          </button>
        </form>
      </section>
      <aside className="panel self-start p-5">
        <div className="flex items-center justify-between gap-2">
          <h2>Suggestions</h2>
          <button
            className="link flex items-center gap-1"
            disabled={busy}
            onClick={() => {
              setTurns([]);
              setDraft("");
            }}
          >
            <Plus size={14} />
            New chat
          </button>
        </div>
        {prompts.map((p) => (
          <button
            key={p}
            disabled={busy}
            className="mt-3 block w-full rounded-lg border border-slate-200 p-3 text-left text-[13px] hover:bg-teal-50"
            onClick={() => {
              setDraft(p);
              input.current?.focus();
            }}
          >
            {p}
          </button>
        ))}
      </aside>
    </div>
  );
}
