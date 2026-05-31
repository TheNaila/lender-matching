import type { Application } from "../types";

type Props = {
  applications: Application[];
  selectedId?: string;
  onSelect: (application: Application) => void;
};

export function ApplicationList({ applications, selectedId, onSelect }: Props) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-200 p-4">
        <h2 className="text-lg font-semibold">Loan Applications</h2>
        <p className="text-sm text-slate-600">Select an application to underwrite.</p>
      </div>
      <div className="divide-y divide-slate-100">
        {applications.map((application) => (
          <button
            key={application.id}
            onClick={() => onSelect(application)}
            className={`block w-full p-4 text-left hover:bg-slate-50 ${
              selectedId === application.id ? "bg-blue-50" : ""
            }`}
          >
            <div className="flex items-center justify-between">
              <div>
                <p className="font-semibold text-slate-950">{application.business.legal_name}</p>
                <p className="text-sm text-slate-600">
                  {application.business.industry} · {application.business.state} · $
                  {application.loan_request.amount.toLocaleString()}
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
                {application.status}
              </span>
            </div>
          </button>
        ))}
        {applications.length === 0 && (
          <div className="p-6 text-sm text-slate-600">No applications yet.</div>
        )}
      </div>
    </div>
  );
}
