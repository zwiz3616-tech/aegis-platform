export interface User {
  id: string;
  email: string;
  full_name: string;
  is_super_admin: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  user: User;
  organization_id: string;
}

export interface ExecutiveOverview {
  period_start: string;
  period_end: string;
  total_revenue: number;
  total_expense: number;
  profit: number;
  margin_pct: number | null;
  budget_planned: number;
  budget_actual: number;
  budget_variance_pct: number | null;
  open_risks: number;
  outstanding_approvals: number;
  open_incidents: number;
  is_demo_data: boolean;
}

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
}

export interface MessageItem {
  id: string;
  role: "user" | "assistant" | "tool";
  content: string;
  tool_calls: unknown[] | null;
  citations: { document_id: string; chunk_id: string }[] | null;
  created_at: string;
}

export interface AgentItem {
  id: string;
  name: string;
  purpose: string;
  status: string;
  model: string;
  max_steps: number;
  max_duration_seconds: number;
}

export interface RiskItem {
  id: string;
  title: string;
  category: string;
  likelihood: number;
  impact: number;
  score: number;
  status: string;
  mitigation: string;
}

export interface IncidentItem {
  id: string;
  title: string;
  severity: string;
  status: string;
  detected_at: string;
}
