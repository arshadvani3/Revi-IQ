import { useState } from "react";

interface HowItWorksProps {
  title: string;
  steps: string[];
}

export function HowItWorks({ title, steps }: HowItWorksProps) {
  const [open, setOpen] = useState(false);

  return (
    <div className="rounded-xl border border-gray-100 bg-white shadow-sm">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between px-4 py-3 text-left"
      >
        <span className="text-sm font-semibold text-revi-navy-800">{title}</span>
        <span className="text-revi-coral text-sm">{open ? "Hide" : "How this works"}</span>
      </button>
      {open && (
        <ol className="space-y-2 px-4 pb-4 text-sm text-gray-600">
          {steps.map((step, i) => (
            <li key={i} className="flex gap-2">
              <span className="font-semibold text-revi-coral">{i + 1}.</span>
              <span>{step}</span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
