import { useState } from "react";
import { KioskView } from "./views/KioskView";
import { MarketingView } from "./views/MarketingView";

type Tab = "kiosk" | "marketing";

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
            <button
              onClick={() => setTab("kiosk")}
              className={`rounded-md px-4 py-1.5 text-sm font-semibold transition ${
                tab === "kiosk"
                  ? "gradient-revi-primary text-white shadow-sm"
                  : "text-gray-500 hover:text-revi-navy-800"
              }`}
            >
              Kiosk
            </button>
            <button
              onClick={() => setTab("marketing")}
              className={`rounded-md px-4 py-1.5 text-sm font-semibold transition ${
                tab === "marketing"
                  ? "gradient-revi-primary text-white shadow-sm"
                  : "text-gray-500 hover:text-revi-navy-800"
              }`}
            >
              Marketing
            </button>
          </nav>
        </div>
      </header>

      {tab === "kiosk" ? <KioskView /> : <MarketingView />}
    </div>
  );
}

export default App;
