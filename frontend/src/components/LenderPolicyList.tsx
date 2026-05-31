import { useState } from "react";
import type { Lender } from "../types";

type Props = {
  lenders: Lender[];
  onSave: (lender: Lender) => Promise<void>;
};

export function LenderPolicyList({ lenders, onSave }: Props) {
  const [selected, setSelected] = useState<Lender | null>(null);
  const [draft, setDraft] = useState("");

  const open = (lender: Lender) => {
    setSelected(lender);
    setDraft(JSON.stringify(lender, null, 2));
  };

  const save = async () => {
    if (!selected) return;
    const parsed = JSON.parse(draft) as Lender;
    await onSave(parsed);
    setSelected(null);
  };

  return (
    <div className="grid gap-5 lg:grid-cols-[360px_1fr]">
      <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 p-4">
          <h2 className="text-lg font-semibold">Lender policies</h2>
          <p className="text-sm text-slate-600">Normalized policy records translated from PDFs.</p>
        </div>
        <div className="divide-y divide-slate-100">
          {lenders.map((lender) => (
            <button
              key={lender.id}
              onClick={() => open(lender)}
              className="block w-full p-4 text-left hover:bg-slate-50"
            >
              <p className="font-semibold">{lender.name}</p>
              <p className="text-sm text-slate-600">
                {lender.programs.length} programs · {lender.criteria.length} lender criteria
              </p>
            </button>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        {selected ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xl font-semibold">{selected.name}</h3>
                <p className="text-sm text-slate-600">
                  Edit the structured policy JSON. Rule schemas are validated by the API.
                </p>
              </div>
              <button
                onClick={save}
                className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800"
              >
                Save policy
              </button>
            </div>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              className="min-h-[620px] w-full font-mono text-xs"
            />
          </div>
        ) : (
          <div className="flex min-h-[420px] items-center justify-center text-sm text-slate-600">
            Select a lender to inspect and edit policy criteria.
          </div>
        )}
      </section>
    </div>
  );
}
