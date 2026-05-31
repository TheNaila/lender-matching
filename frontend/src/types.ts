export type Business = {
  legal_name: string;
  dba?: string | null;
  industry: string;
  naics?: string | null;
  state: string;
  years_in_business: number;
  annual_revenue?: number | null;
  fleet_size?: number | null;
  ownership_type?: string | null;
  has_physical_location: boolean;
};

export type PersonalGuarantor = {
  name: string;
  ownership_percent: number;
  fico_score?: number | null;
  is_homeowner: boolean;
  years_at_residence?: number | null;
  citizenship?: string | null;
  has_cdl: boolean;
  cdl_years?: number | null;
  bankruptcies_discharged_years_ago?: number | null;
  has_judgments: boolean;
  has_foreclosures: boolean;
  has_repossessions: boolean;
  has_tax_liens: boolean;
  collections_or_chargeoffs_last_3_years: boolean;
};

export type BusinessCredit = {
  paynet_score?: number | null;
  comparable_credit_amount: number;
  clean_payment_months: number;
  revolving_available_percent?: number | null;
  has_recent_default: boolean;
};

export type LoanRequest = {
  amount: number;
  term_months?: number | null;
  purpose?: string | null;
  private_party_sale: boolean;
  sale_leaseback: boolean;
  refinance: boolean;
  soft_cost_percent: number;
  broker_points: number;
};

export type EquipmentDetails = {
  equipment_type: string;
  category: string;
  model_year?: number | null;
  mileage?: number | null;
  titled_asset: boolean;
  condition?: string | null;
  essential_use: boolean;
  medical_license_type?: string | null;
};

export type ApplicationPayload = {
  status: string;
  business: Business;
  guarantors: PersonalGuarantor[];
  business_credit: BusinessCredit;
  loan_request: LoanRequest;
  equipment: EquipmentDetails;
};

export type Application = ApplicationPayload & {
  id: string;
  created_at: string;
  updated_at: string;
};

export type PolicyCriterion = {
  id: string;
  program_id?: string | null;
  key: string;
  description: string;
  severity: string;
  weight: number;
  rule_json: Record<string, unknown>;
  source_reference?: string | null;
  enabled: boolean;
};

export type LenderProgram = {
  id: string;
  name: string;
  tier?: string | null;
  min_amount?: number | null;
  max_amount?: number | null;
  max_term_months?: number | null;
  rate_text?: string | null;
  metadata_json: Record<string, unknown>;
  criteria: PolicyCriterion[];
};

export type Lender = {
  id: string;
  name: string;
  contact: Record<string, unknown>;
  active: boolean;
  version: string;
  criteria: PolicyCriterion[];
  programs: LenderProgram[];
};

export type CriterionResult = {
  id: string;
  criterion_id?: string | null;
  key: string;
  outcome: string;
  passed: boolean;
  severity: string;
  weight: number;
  message: string;
  details_json: Record<string, unknown>;
};

export type MatchResult = {
  id: string;
  lender_id: string;
  program_id?: string | null;
  status: string;
  eligible: boolean;
  fit_score: number;
  summary: string;
  criterion_results: CriterionResult[];
};

export type UnderwritingRun = {
  id: string;
  application_id: string;
  status: string;
  started_at: string;
  completed_at?: string | null;
  error?: string | null;
  match_results: MatchResult[];
};
