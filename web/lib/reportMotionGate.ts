import { createHash } from "node:crypto";

type MotionHeader = Record<string, unknown>;

function encode(value: unknown): unknown {
  if (Array.isArray(value)) return ["array", value.map(encode)];
  if (value && typeof value === "object") {
    const entries = Object.entries(value).sort(([a], [b]) => Buffer.compare(Buffer.from(a), Buffer.from(b)));
    return ["object", entries.map(([key, item]) => [key, encode(item)])];
  }
  if (typeof value === "number") {
    const bytes = Buffer.alloc(8);
    bytes.writeDoubleBE(value || 0);
    return ["number", bytes.toString("hex")];
  }
  return value ?? null;
}

// engine/motion/schema.py::validation_digest. The worker checks again just before rendering.
export function savedMotionIsCurrent(
  header: MotionHeader, cuts: unknown, factSheet: unknown, financialReasoning?: unknown,
): boolean {
  if (!factSheet || typeof factSheet !== "object" || Array.isArray(factSheet)
    || !Array.isArray(cuts) || cuts.length === 0
    || !Array.isArray(header.block_reasons) || header.block_reasons.length > 0) return false;
  const data = ["report-motion-v5", header.title_lines, header.broker, header.block_reasons, cuts, factSheet];
  if (cuts.some(cut => cut && typeof cut === "object" && Object.hasOwn(cut, "motion_review"))) {
    data[0] = "report-motion-v5-m2";
    data.push(financialReasoning ?? null);
  }
  const digest = createHash("sha256").update(JSON.stringify(encode(data))).digest("hex");
  return header.motion_validation === digest;
}

export function savedMotionBlockReasons(
  header: MotionHeader, cuts: unknown, factSheet: unknown, financialReasoning?: unknown,
): string[] {
  if (savedMotionIsCurrent(header, cuts, factSheet, financialReasoning)) return [];
  const reasons = Array.isArray(header.block_reasons)
    ? header.block_reasons.filter((r): r is string => typeof r === "string" && r.startsWith("motion_"))
    : [];
  return reasons.length ? reasons : ["motion_validation_stale"];
}

export function isReportMotion(directive: { version_type?: unknown; header?: MotionHeader | null }): boolean {
  return directive.version_type === "motion" || directive.header?.version_type === "motion";
}
