"use client";

import { useCallback, useMemo, useState } from "react";
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  type Node,
  type Edge,
  type Connection,
  type NodeChange,
  type EdgeChange,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { nodeTypes } from "./WorkflowNode";
import {
  IMPLEMENTED_STEP_TYPES,
  STEP_TYPE_DESCRIPTIONS,
  STEP_TYPE_LABELS,
  type BackendWorkflowDefinition,
  type WorkflowNodeData,
} from "./types";

type FlowNode = Node<WorkflowNodeData>;

function toFlowGraph(definition: BackendWorkflowDefinition): { nodes: FlowNode[]; edges: Edge[] } {
  const nodes: FlowNode[] = definition.nodes.map((n, i) => ({
    id: n.id,
    type: "workflowStep",
    position: n.position ?? { x: 120, y: 80 + i * 110 },
    data: { stepType: n.type, config: n.config },
  }));
  const edges: Edge[] = definition.edges
    .filter((e) => e.from !== "__start__")
    .map((e) => ({ id: `${e.from}->${e.to}`, source: e.from, target: e.to }));
  return { nodes, edges };
}

function toBackendDefinition(nodes: FlowNode[], edges: Edge[]): BackendWorkflowDefinition {
  const triggerNode = nodes.find((n) => n.data.stepType === "trigger");
  const backendEdges = edges.map((e) => ({ from: e.source, to: e.target }));
  if (triggerNode) {
    backendEdges.unshift({ from: "__start__", to: triggerNode.id });
  }
  return {
    nodes: nodes.map((n) => ({
      id: n.id,
      type: n.data.stepType,
      config: n.data.config,
      position: n.position,
    })),
    edges: backendEdges,
  };
}

const EMPTY_DEFINITION: BackendWorkflowDefinition = {
  nodes: [{ id: "start", type: "trigger", config: {}, position: { x: 120, y: 40 } }],
  edges: [],
};

export function WorkflowEditor({
  initialDefinition,
  onSave,
  saving,
}: {
  initialDefinition?: BackendWorkflowDefinition;
  onSave: (definition: BackendWorkflowDefinition) => void;
  saving: boolean;
}) {
  const initial = useMemo(() => toFlowGraph(initialDefinition ?? EMPTY_DEFINITION), [initialDefinition]);
  const [nodes, setNodes] = useState<FlowNode[]>(initial.nodes);
  const [edges, setEdges] = useState<Edge[]>(initial.edges);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const onNodesChange = useCallback(
    (changes: NodeChange[]) => setNodes((nds) => applyNodeChanges(changes, nds) as FlowNode[]),
    []
  );
  const onEdgesChange = useCallback(
    (changes: EdgeChange[]) => setEdges((eds) => applyEdgeChanges(changes, eds)),
    []
  );
  const onConnect = useCallback((connection: Connection) => setEdges((eds) => addEdge(connection, eds)), []);

  function addNode(stepType: string) {
    const id = `${stepType}_${Date.now().toString(36)}`;
    setNodes((nds) => [
      ...nds,
      {
        id,
        type: "workflowStep",
        position: { x: 360, y: 80 + nds.length * 70 },
        data: { stepType, config: {} },
      },
    ]);
  }

  const selectedNode = nodes.find((n) => n.id === selectedId) ?? null;

  function updateSelectedConfig(key: string, value: string) {
    if (!selectedNode) return;
    let parsed: unknown = value;
    if (value === "true") parsed = true;
    else if (value === "false") parsed = false;
    else if (value !== "" && !Number.isNaN(Number(value))) parsed = Number(value);
    setNodes((nds) =>
      nds.map((n) =>
        n.id === selectedNode.id ? { ...n, data: { ...n.data, config: { ...n.data.config, [key]: parsed } } } : n
      )
    );
  }

  return (
    <div className="flex h-[70vh] gap-4">
      <div className="w-48 shrink-0 space-y-2">
        <div className="text-xs font-medium uppercase tracking-wide text-ink-muted">Add step</div>
        {IMPLEMENTED_STEP_TYPES.map((t) => (
          <button
            key={t}
            onClick={() => addNode(t)}
            title={STEP_TYPE_DESCRIPTIONS[t]}
            className="block w-full rounded-md border border-surface-border px-3 py-2 text-left text-xs text-ink-secondary hover:border-accent-blue hover:text-ink-primary"
          >
            {STEP_TYPE_LABELS[t]}
          </button>
        ))}
        <button
          onClick={() => onSave(toBackendDefinition(nodes, edges))}
          disabled={saving}
          className="mt-4 w-full rounded-md bg-accent-blue px-3 py-2 text-xs font-medium text-white disabled:opacity-60"
        >
          {saving ? "Saving…" : "Save workflow"}
        </button>
      </div>

      <div className="flex-1 rounded-lg border border-surface-border bg-surface-raised">
        <ReactFlowProvider>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_, node) => setSelectedId(node.id)}
            onPaneClick={() => setSelectedId(null)}
            nodeTypes={nodeTypes}
            fitView
            colorMode="dark"
          >
            <Background />
            <Controls />
          </ReactFlow>
        </ReactFlowProvider>
      </div>

      <div className="w-64 shrink-0 rounded-lg border border-surface-border bg-surface-card p-3">
        <div className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-muted">Step config</div>
        {!selectedNode && <div className="text-xs text-ink-muted">Select a step to edit its configuration.</div>}
        {selectedNode && (
          <div className="space-y-2">
            <div className="text-sm text-ink-primary">{STEP_TYPE_LABELS[selectedNode.data.stepType] ?? selectedNode.data.stepType}</div>
            <p className="text-[11px] text-ink-muted">{STEP_TYPE_DESCRIPTIONS[selectedNode.data.stepType] ?? "Not an implemented step type — will be skipped at execution."}</p>
            {["condition", "transform", "approval", "notification"].includes(String(selectedNode.data.stepType)) && (
              <ConfigFields stepType={String(selectedNode.data.stepType)} config={selectedNode.data.config} onChange={updateSelectedConfig} />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function ConfigFields({
  stepType,
  config,
  onChange,
}: {
  stepType: string;
  config: Record<string, unknown>;
  onChange: (key: string, value: string) => void;
}) {
  const fieldsByType: Record<string, string[]> = {
    condition: ["field", "operator", "value"],
    transform: ["source_field", "target_field", "operation"],
    approval: ["reason"],
    notification: ["message"],
  };
  const fields = fieldsByType[stepType] ?? [];
  return (
    <>
      {fields.map((key) => (
        <div key={key}>
          <label className="block text-[10px] uppercase tracking-wide text-ink-muted">{key}</label>
          <input
            defaultValue={String(config[key] ?? "")}
            onBlur={(e) => onChange(key, e.target.value)}
            className="w-full rounded-md border border-surface-border bg-surface-raised px-2 py-1 text-xs text-ink-primary"
          />
        </div>
      ))}
    </>
  );
}
