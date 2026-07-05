import { useState } from "react";

export function TrustAndSafetyPanel() {
  const [open, setOpen] = useState(false);

  return (
    <div className="mx-auto max-w-5xl px-4 pb-8">
      <div className="rounded-xl border border-gray-100 bg-white shadow-sm">
        <button
          type="button"
          onClick={() => setOpen((o) => !o)}
          className="flex w-full items-center justify-between px-4 py-3 text-left"
        >
          <span className="flex items-center gap-2 text-sm font-semibold text-revi-navy-800">
            🛡️ Trust &amp; Safety
          </span>
          <span className="text-sm text-revi-coral">{open ? "Hide" : "How we measure this"}</span>
        </button>
        {open && (
          <div className="space-y-2 px-4 pb-4 text-sm text-gray-600">
            <p>
              Every AI-generated line on this site is checked against the real data before it's shown.
              Anything that doesn't match a real item, price, or restaurant gets replaced with a safe
              deterministic default instead.
            </p>
            <p>
              Customers with a known dietary restriction are never shown a conflicting item. This is
              enforced in code before ranking runs, not a prompt instruction the model could ignore.
            </p>
            <p>
              Recommendation quality is measured offline against held-out historical data (see{" "}
              <code className="rounded bg-gray-100 px-1 py-0.5 text-xs">eval/README.md</code> in the
              repo for the numbers and their limitations). This is a portfolio demo on synthetic data,
              not a production metric.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
