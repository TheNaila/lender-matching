import { FormEvent, ReactNode, useState } from "react";
import type { ApplicationPayload } from "../types";

const defaultPayload: ApplicationPayload = {
  status: "submitted",
  business: {
    legal_name: "Summit Contractors LLC",
    industry: "Construction",
    state: "TX",
    years_in_business: 6,
    annual_revenue: 3200000,
    fleet_size: 4,
    has_physical_location: true,
  },
  guarantors: [
    {
      name: "Alex Rivera",
      ownership_percent: 100,
      fico_score: 724,
      is_homeowner: true,
      years_at_residence: 6,
      citizenship: "US",
      has_cdl: false,
      cdl_years: null,
      bankruptcies_discharged_years_ago: null,
      has_judgments: false,
      has_foreclosures: false,
      has_repossessions: false,
      has_tax_liens: false,
      collections_or_chargeoffs_last_3_years: false,
    },
  ],
  business_credit: {
    paynet_score: 682,
    comparable_credit_amount: 120000,
    clean_payment_months: 18,
    revolving_available_percent: 62,
    has_recent_default: false,
  },
  loan_request: {
    amount: 95000,
    term_months: 60,
    purpose: "Excavator purchase",
    private_party_sale: false,
    sale_leaseback: false,
    refinance: false,
    soft_cost_percent: 5,
    broker_points: 6,
  },
  equipment: {
    equipment_type: "Excavator",
    category: "Construction Equipment",
    model_year: 2022,
    mileage: null,
    titled_asset: false,
    condition: "Used",
    essential_use: true,
    medical_license_type: null,
  },
};

type Props = {
  onSubmit: (payload: ApplicationPayload) => Promise<void>;
};

export function ApplicationForm({ onSubmit }: Props) {
  const [payload, setPayload] = useState<ApplicationPayload>(defaultPayload);
  const [saving, setSaving] = useState(false);

  const update = (path: string, value: string | number | boolean | null) => {
    setPayload((current) => {
      const next = structuredClone(current);
      const parts = path.split(".");
      let target: Record<string, unknown> = next as unknown as Record<string, unknown>;
      for (const part of parts.slice(0, -1)) {
        target = target[part] as Record<string, unknown>;
      }
      target[parts[parts.length - 1]] = value;
      return next;
    });
  };

  const updateGuarantor = (field: string, value: string | number | boolean | null) => {
    setPayload((current) => {
      const next = structuredClone(current);
      next.guarantors[0] = { ...next.guarantors[0], [field]: value };
      return next;
    });
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await onSubmit(payload);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-6">
      <Section title="Borrower / Business">
        <Input label="Legal name" value={payload.business.legal_name} onChange={(v) => update("business.legal_name", v)} />
        <Input label="Industry" value={payload.business.industry} onChange={(v) => update("business.industry", v)} />
        <Input label="State" value={payload.business.state} onChange={(v) => update("business.state", v.toUpperCase().slice(0, 2))} />
        <Input label="Years in business" type="number" value={payload.business.years_in_business} onChange={(v) => update("business.years_in_business", Number(v))} />
        <Input label="Annual revenue" type="number" value={payload.business.annual_revenue ?? ""} onChange={(v) => update("business.annual_revenue", Number(v))} />
        <Input label="Fleet size" type="number" value={payload.business.fleet_size ?? ""} onChange={(v) => update("business.fleet_size", Number(v))} />
      </Section>

      <Section title="Personal Guarantor">
        <Input label="Name" value={payload.guarantors[0].name} onChange={(v) => updateGuarantor("name", v)} />
        <Input label="Ownership %" type="number" value={payload.guarantors[0].ownership_percent} onChange={(v) => updateGuarantor("ownership_percent", Number(v))} />
        <Input label="FICO" type="number" value={payload.guarantors[0].fico_score ?? ""} onChange={(v) => updateGuarantor("fico_score", Number(v))} />
        <Input label="Citizenship" value={payload.guarantors[0].citizenship ?? ""} onChange={(v) => updateGuarantor("citizenship", v)} />
        <Checkbox label="Homeowner" checked={payload.guarantors[0].is_homeowner} onChange={(v) => updateGuarantor("is_homeowner", v)} />
        <Checkbox label="Has CDL" checked={payload.guarantors[0].has_cdl} onChange={(v) => updateGuarantor("has_cdl", v)} />
      </Section>

      <Section title="Business Credit">
        <Input label="PayNet score" type="number" value={payload.business_credit.paynet_score ?? ""} onChange={(v) => update("business_credit.paynet_score", Number(v))} />
        <Input label="Comparable credit amount" type="number" value={payload.business_credit.comparable_credit_amount} onChange={(v) => update("business_credit.comparable_credit_amount", Number(v))} />
        <Input label="Clean payment months" type="number" value={payload.business_credit.clean_payment_months} onChange={(v) => update("business_credit.clean_payment_months", Number(v))} />
        <Input label="Revolving available %" type="number" value={payload.business_credit.revolving_available_percent ?? ""} onChange={(v) => update("business_credit.revolving_available_percent", Number(v))} />
      </Section>

      <Section title="Loan Request & Equipment">
        <Input label="Amount" type="number" value={payload.loan_request.amount} onChange={(v) => update("loan_request.amount", Number(v))} />
        <Input label="Term months" type="number" value={payload.loan_request.term_months ?? ""} onChange={(v) => update("loan_request.term_months", Number(v))} />
        <Input label="Broker points" type="number" value={payload.loan_request.broker_points} onChange={(v) => update("loan_request.broker_points", Number(v))} />
        <Input label="Equipment type" value={payload.equipment.equipment_type} onChange={(v) => update("equipment.equipment_type", v)} />
        <Input label="Equipment category" value={payload.equipment.category} onChange={(v) => update("equipment.category", v)} />
        <Input label="Model year" type="number" value={payload.equipment.model_year ?? ""} onChange={(v) => update("equipment.model_year", Number(v))} />
      </Section>

      <button
        type="submit"
        disabled={saving}
        className="rounded-lg bg-blue-700 px-5 py-3 text-sm font-semibold text-white shadow hover:bg-blue-800 disabled:opacity-60"
      >
        {saving ? "Saving..." : "Create application"}
      </button>
    </form>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="mb-4 text-lg font-semibold">{title}</h2>
      <div className="grid gap-4 md:grid-cols-3">{children}</div>
    </section>
  );
}

function Input({
  label,
  value,
  onChange,
  type = "text",
}: {
  label: string;
  value: string | number;
  type?: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="flex flex-col gap-1">
      {label}
      <input type={type} value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function Checkbox({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <label className="flex items-center gap-2 pt-7">
      <input
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="h-4 w-4"
      />
      {label}
    </label>
  );
}
