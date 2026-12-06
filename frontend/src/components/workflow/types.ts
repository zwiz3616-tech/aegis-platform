export const IMPLEMENTED_STEP_TYPES = [
  "trigger",
  "condition",
  "transform",
  "approval",
  "notification",
  "output",
] as const;

export type StepType = (typeof IMPLEMENTED_STEP_TYPES)[number] | string;

export function isImplementedStepType(type: string): type is (typeof IMPLEMENTED_STEP_TYPES)[number] {
  return (IMPLEMENTED_STEP_TYPES as readonly string[]).includes(type);
}

export interface WorkflowNodeData {
  stepType: StepType;
  config: Record<string, unknown>;
  [key: string]: unknown;
}

export interface BackendWorkflowNode {
  id: string;
  type: StepType;
  config: Record<string, unknown>;
  position?: { x: number; y: number };
}

export interface BackendWorkflowEdge {
  from: string;
  to: string;
}

export interface BackendWorkflowDefinition {
  nodes: BackendWorkflowNode[];
  edges: BackendWorkflowEdge[];
}

export const STEP_TYPE_LABELS: Record<string, string> = {
  trigger: "Trigger",
  condition: "Condition",
  transform: "Transform",
  approval: "Approval",
  notification: "Notification",
  output: "Output",
};

export const STEP_TYPE_DESCRIPTIONS: Record<string, string> = {
  trigger: "Entry point. No configuration.",
  condition: "Branches on { field, operator: lt|gt|eq, value }. Stops the run if false.",
  transform: "Copies or multiplies { source_field, target_field, operation }.",
  approval: "Pauses the run and creates a pending ApprovalRequest with { reason }.",
  notification: "Writes an audit-log notification event with { message }.",
  output: "Terminal step that returns the current context.",
};
