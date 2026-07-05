import { useState } from "react";
import { TrustAndSafetyPanel } from "./components/TrustAndSafetyPanel";
import { DiscoverView } from "./views/DiscoverView";
import { KioskView } from "./views/KioskView";
import { MarketingView } from "./views/MarketingView";

type Tab = "kiosk" | "marketing" | "discover";

const TAB_LABELS: Record<Tab, string> = {
  kiosk: "Kiosk",
  marketing: "Marketing",
  discover: "Discover",
};

const TAB_VIEWS: Record<Tab, () => React.ReactElement> = {
  kiosk: () => <KioskView />,
  marketing: () => <MarketingView />,
  discover: () => <DiscoverView />,
};

function App() {
  const [tab, setTab] = useState<Tab>("kiosk");

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-100 bg-white shadow-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5">
          <div className="flex items-center gap-2.5">
            <div className="gradient-revi-primary flex h-8 w-8 items-center justify-center rounded-lg text-sm font-bold text-white shadow-sm">
              R
            </div>
            <span className="text-lg font-bold text-revi-navy-800">Revi IQ</span>
            <span className="hidden text-xs text-gray-400 sm:inline">customer intelligence demo</span>
          </div>
          <nav className="flex gap-1 rounded-lg bg-gray-100 p-1">
            {(Object.keys(TAB_LABELS) as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`rounded-md px-4 py-1.5 text-sm font-semibold transition ${
                  tab === t ? "gradient-revi-primary text-white shadow-sm" : "text-gray-500 hover:text-revi-navy-800"
                }`}
              >
                {TAB_LABELS[t]}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {TAB_VIEWS[tab]()}

      <TrustAndSafetyPanel />
    </div>
  );
}

export default App;
