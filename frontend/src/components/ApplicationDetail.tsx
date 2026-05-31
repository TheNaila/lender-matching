import type { Application, UnderwritingRun } from "../types";

type Props = {
  application: Application;
  latestRun?: UnderwritingRun;
  onRun: (applicationId: string) => Promise<void>;
};

export function ApplicationDetail({ application, latestRun, onRun }: Props) {
  return (
    <div className="space-y-5">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold">{application.business.legal_name}</h2>
            <p className="text-sm text-slate-600">
              {application.business.industry} · {application.business.years_in_business} years TIB ·{" "}
              {application.business.state}
            </p>
          </div>
          <button
            onClick={() => onRun(application.id)}
            className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
          >
            Run underwriting
          </button>
        </div>
        <dl className="mt-5 grid gap-4 md:grid-cols-4">
          <Fact label="Amount" value={`$${application.loan_request.amount.toLocaleString()}`} />
          <Fact label="FICO" value={String(application.guarantors[0]?.fico_score ?? "N/A")} />
          <Fact label="PayNet" value={String(application.business_credit.paynet_score ?? "N/A")} />
          <Fact label="Equipment" value={application.equipment.equipment_type} />
        </dl>
      </section>

      {latestRun && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="font-semibold">Latest underwriting run</h3>
          <p className="mt-1 text-sm text-slate-600">
            Status: <span className="font-medium">{latestRun.status}</span> · Run ID: {latestRun.id}
          </p>
          {latestRun.error && <p className="mt-2 text-sm text-red-700">{latestRun.error}</p>}
        </section>
      )}
    </div>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</dt>
      <dd className="mt-1 font-semibold text-slate-950">{value}</dd>
    </div>
  );
}
