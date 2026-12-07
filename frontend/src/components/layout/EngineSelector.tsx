"use client";
import { clsx } from "clsx";
import { useWorkspaceStore } from "@/store/workspace";
import { EngineId } from "@/types/api";

const ENGINES: { id: EngineId; label: string; hint: string }[] = [
  { id: "cadquery", label: "CadQuery", hint: "Parametric B-Rep (Python) — best for exact STEP / printing" },
  { id: "forma", label: "Forma", hint: "Fast mesh modeling (Forma-Pipe DSL) — millisecond iterations" },
];

export function EngineSelector() {
  const { selectedEngine, setSelectedEngine, isStreaming } = useWorkspaceStore();

  return (
    <div
      role="radiogroup"
      aria-label="Modeling engine"
      className="flex items-center rounded-lg border border-surface-500 bg-surface-700 p-0.5 text-xs"
    >
      {ENGINES.map((e) => (
        <button
          key={e.id}
          role="radio"
          aria-checked={selectedEngine === e.id}
          title={e.hint}
          disabled={isStreaming}
          onClick={() => setSelectedEngine(e.id)}
          className={clsx(
            "px-2.5 py-1 rounded-md font-medium transition-colors disabled:opacity-50",
            selectedEngine === e.id
              ? "bg-brand-500/20 text-brand-300"
              : "text-surface-300 hover:text-surface-100"
          )}
        >
          {e.label}
        </button>
      ))}
    </div>
  );
}
