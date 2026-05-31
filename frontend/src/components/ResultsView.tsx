import type { Lender, MatchResult } from "../types";

type Props = {
  results: MatchResult[];
  lenders: Lender[];
};

export function ResultsView({ results, lenders }: Props) {
  const lenderName = (id: string) => lenders.find((lender) => lender.id === id)?.name ?? id;
  const programName = (result: MatchResult) => {
    const lender = lenders.find((item) => item.id === result.lender_id);
    return lender?.programs.find((program) => program.id === result.program_id)?.name ?? "No program";
  };

  const matched = results.filter((result) => result.eligible);
  const unmatched = results.filter((result) => !result.eligible);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-200 p-5">
        <h2 className="text-lg font-semibold">Match Results</h2>
        <p className="text-sm text-slate-600">
          {matched.length} matched · {unmatched.length} unmatched
        </p>
      </div>
      <div className="divide-y divide-slate-100">
        {[...matched, ...unmatched].map((result) => (
          <article key={result.id} className="p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                      result.eligible
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-red-100 text-red-800"
                    }`}
                  >
                    {result.eligible ? "Matched" : "Unmatched"}
                  </span>
                  <span className="text-sm text-slate-500">Fit score {result.fit_score}%</span>
                </div>
                <h3 className="mt-2 text-xl font-semibold">{lenderName(result.lender_id)}</h3>
                <p className="text-sm text-slate-600">{programName(result)}</p>
                <p className="mt-2 text-sm text-slate-700">{result.summary}</p>
              </div>
            </div>
            <div className="mt-4 overflow-hidden rounded-xl border border-slate-200">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="p-3">Criterion</th>
                    <th className="p-3">Outcome</th>
                    <th className="p-3">Severity</th>
                    <th className="p-3">Explanation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.criterion_results.map((criterion) => (
                    <tr key={criterion.id}>
                      <td className="p-3 font-medium">{criterion.key}</td>
                      <td className="p-3">
                        <span className={badgeClass(criterion.outcome)}>{criterion.outcome}</span>
                      </td>
                      <td className="p-3">{criterion.severity}</td>
                      <td className="p-3 text-slate-700">{criterion.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
        ))}
        {results.length === 0 && (
          <div className="p-6 text-sm text-slate-600">Run underwriting to see results.</div>
        )}
      </div>
    </section>
  );
}

function badgeClass(outcome: string) {
  const base = "rounded-full px-2 py-1 text-xs font-semibold";
  if (outcome === "pass") return `${base} bg-emerald-100 text-emerald-800`;
  if (outcome === "fail") return `${base} bg-red-100 text-red-800`;
  if (outcome === "warn") return `${base} bg-amber-100 text-amber-800`;
  return `${base} bg-slate-100 text-slate-700`;
}
