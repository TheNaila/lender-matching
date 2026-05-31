import { PropsWithChildren } from "react";

type Props = PropsWithChildren<{
  activeTab: string;
  onTabChange: (tab: string) => void;
}>;

export function Layout({ activeTab, onTabChange, children }: Props) {
  const tabs = [
    ["applications", "Applications"],
    ["new", "New Application"],
    ["policies", "Lender Policies"],
  ];

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-5">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wide text-blue-700">
              Equipment Finance
            </p>
            <h1 className="text-3xl font-bold text-slate-950">
              Underwriting & Lender Matching
            </h1>
            <p className="mt-2 max-w-3xl text-sm text-slate-600">
              Policy-driven eligibility, tier selection, fit scoring, and criterion-level
              explanations from normalized lender guidelines.
            </p>
          </div>
          <nav className="mt-5 flex gap-2">
            {tabs.map(([key, label]) => (
              <button
                key={key}
                onClick={() => onTabChange(key)}
                className={`rounded-full px-4 py-2 text-sm font-medium ${
                  activeTab === key
                    ? "bg-blue-700 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
    </div>
  );
}
