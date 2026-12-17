/** 已知非数据键：不在表格中呈现（另有专属 UI） */
const META_KEYS = new Set(["method_note", "strategy", "artifact", "chart_error", "plot_rev"]);

type Scalar = string | number | boolean | null;

const isScalar = (value: unknown): value is Scalar =>
  value === null || ["string", "number", "boolean"].includes(typeof value);

const fmt = (value: unknown): string => {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : String(Math.round(value * 1e4) / 1e4);
  }
  if (typeof value === "boolean") return value ? "是" : "否";
  return String(value);
};

interface KVTable {
  kind: "kv";
  rows: [string, string][];
}
interface MatrixTable {
  kind: "matrix";
  title: string;
  columns: string[];
  rows: string[][];
}
type Section = KVTable | MatrixTable;

/** 把任意 result 对象拆成「指标键值表 + 若干数据子表」 */
export function resultToSections(result: Record<string, unknown>): Section[] {
  const kv: [string, string][] = [];
  const tables: Section[] = [];

  const walk = (prefix: string, source: Record<string, unknown>) => {
    for (const [key, value] of Object.entries(source)) {
      if (META_KEYS.has(key)) continue;
      const label = prefix ? `${prefix}.${key}` : key;
      if (isScalar(value)) {
        kv.push([label, fmt(value)]);
      } else if (Array.isArray(value)) {
        const objects = value.filter(
          (item): item is Record<string, unknown> =>
            typeof item === "object" && item !== null && !Array.isArray(item)
        );
        if (objects.length > 0) {
          const columns = [...new Set(objects.flatMap((item) => Object.keys(item)))]
            .filter((key) => !META_KEYS.has(key));
          if (columns.length === 0) continue;
          tables.push({
            kind: "matrix",
            title: label,
            columns,
            rows: objects.map((item) => columns.map((col) => fmt(item[col]))),
          });
        } else if (value.length > 0) {
          kv.push([label, value.map((item) => fmt(item)).join("、")]);
        }
      } else if (typeof value === "object" && value !== null) {
        walk(label, value as Record<string, unknown>);
      }
    }
  };

  walk("", result);
  if (kv.length > 0) tables.unshift({ kind: "kv", rows: kv });
  return tables;
}
