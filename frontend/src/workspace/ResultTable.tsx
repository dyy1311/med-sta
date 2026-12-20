import { useMemo } from "react";
import { resultToSections } from "./resultSections";

export default function ResultTable({
  result,
  compact = false,
}: {
  /** 缺省容忍：历史报告/异常步骤可能没有 result 字段，不能因此整块崩掉 */
  result?: Record<string, unknown>;
  compact?: boolean;
}) {
  const sections = useMemo(() => resultToSections(result ?? {}), [result]);
  if (sections.length === 0) return null;

  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      {sections.map((section, index) =>
        section.kind === "kv" ? (
          <table
            key={`kv-${index}`}
            className="w-full text-left text-xs"
            data-testid={`result-kv-${index}`}
          >
            <tbody>
              {section.rows.map(([label, value]) => (
                <tr key={label} className="border-b border-ink/5 last:border-0">
                  <td className="whitespace-nowrap py-1 pr-3 text-ink-muted">{label}</td>
                  <td className="num py-1 font-medium text-ink">{value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div key={`mx-${index}`}>
            {section.title && (
              <p className="mb-1 text-[11px] font-medium text-ink-muted">{section.title}</p>
            )}
            <div className="overflow-x-auto rounded-lg border border-ink/8">
              <table
                className="w-full text-left text-xs"
                data-testid={`result-matrix-${index}`}
              >
                <thead>
                  <tr className="border-b border-ink/8 bg-surface-raised text-ink-muted">
                    {section.columns.map((col) => (
                      <th key={col} className="whitespace-nowrap px-2 py-1 font-medium">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {section.rows.map((row, rowIndex) => (
                    <tr
                      key={rowIndex}
                      className={`transition-colors hover:bg-primary-soft/50 ${
                        rowIndex % 2 ? "bg-surface-page/60" : ""
                      }`}
                    >
                      {row.map((cell, cellIndex) => (
                        <td key={cellIndex} className="num whitespace-nowrap px-2 py-1 text-ink">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )
      )}
    </div>
  );
}
