import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { ApplicationDetail } from "./components/ApplicationDetail";
import { ApplicationForm } from "./components/ApplicationForm";
import { ApplicationList } from "./components/ApplicationList";
import { Layout } from "./components/Layout";
import { LenderPolicyList } from "./components/LenderPolicyList";
import { ResultsView } from "./components/ResultsView";
import type { Application, ApplicationPayload, Lender, UnderwritingRun } from "./types";

export default function App() {
  const [tab, setTab] = useState("applications");
  const [applications, setApplications] = useState<Application[]>([]);
  const [lenders, setLenders] = useState<Lender[]>([]);
  const [selectedApplicationId, setSelectedApplicationId] = useState<string | undefined>();
  const [latestRun, setLatestRun] = useState<UnderwritingRun | undefined>();
  const [error, setError] = useState<string | undefined>();

  const selectedApplication = useMemo(
    () => applications.find((application) => application.id === selectedApplicationId),
    [applications, selectedApplicationId],
  );

  const refresh = async () => {
    const [applicationData, lenderData] = await Promise.all([
      api.listApplications(),
      api.listLenders(),
    ]);
    setApplications(applicationData);
    setLenders(lenderData);
    setSelectedApplicationId((current) => current ?? applicationData[0]?.id);
  };

  useEffect(() => {
    refresh().catch((err: Error) => setError(err.message));
  }, []);

  const createApplication = async (payload: ApplicationPayload) => {
    const created = await api.createApplication(payload);
    await refresh();
    setSelectedApplicationId(created.id);
    setTab("applications");
  };

  const runUnderwriting = async (applicationId: string) => {
    const run = await api.createRun(applicationId);
    setLatestRun(run);
  };

  const saveLender = async (lender: Lender) => {
    await api.updateLender(lender);
    await refresh();
  };

  return (
    <Layout activeTab={tab} onTabChange={setTab}>
      {error && (
        <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error}
        </div>
      )}

      {tab === "new" && <ApplicationForm onSubmit={createApplication} />}

      {tab === "policies" && <LenderPolicyList lenders={lenders} onSave={saveLender} />}

      {tab === "applications" && (
        <div className="grid gap-6 lg:grid-cols-[390px_1fr]">
          <ApplicationList
            applications={applications}
            selectedId={selectedApplicationId}
            onSelect={(application) => {
              setSelectedApplicationId(application.id);
              setLatestRun(undefined);
            }}
          />
          <div className="space-y-6">
            {selectedApplication ? (
              <>
                <ApplicationDetail
                  application={selectedApplication}
                  latestRun={latestRun}
                  onRun={runUnderwriting}
                />
                <ResultsView results={latestRun?.match_results ?? []} lenders={lenders} />
              </>
            ) : (
              <div className="rounded-2xl border border-slate-200 bg-white p-8 text-sm text-slate-600 shadow-sm">
                Create an application to begin underwriting.
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
