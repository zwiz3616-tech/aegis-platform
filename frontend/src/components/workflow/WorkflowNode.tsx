import { Handle, Position, type NodeProps } from "@xyflow/react";
import { isImplementedStepType, STEP_TYPE_LABELS, type WorkflowNodeData } from "./types";

export function WorkflowNode({ data, selected }: NodeProps) {
  const nodeData = data as unknown as WorkflowNodeData;
  const implemented = isImplementedStepType(nodeData.stepType);
  const label = STEP_TYPE_LABELS[nodeData.stepType] ?? nodeData.stepType;

  return (
    <div
      className={`min-w-[160px] rounded-md border px-3 py-2 text-xs shadow-sm ${
        selected ? "border-accent-blue" : "border-surface-border"
      } ${implemented ? "bg-surface-card" : "bg-surface-card/60 border-dashed"}`}
    >
      <Handle type="target" position={Position.Top} className="!bg-accent-blue" />
      <div className="flex items-center justify-between gap-2">
        <span className="font-medium text-ink-primary">{label}</span>
        {!implemented && (
          <span className="rounded-full border border-state-warning/40 bg-state-warning/10 px-1.5 py-0.5 text-[9px] text-state-warning">
            not executable
          </span>
        )}
      </div>
      <Handle type="source" position={Position.Bottom} className="!bg-accent-blue" />
    </div>
  );
}

export const nodeTypes = { workflowStep: WorkflowNode };
