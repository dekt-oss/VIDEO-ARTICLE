// 논문 2.5D 모션 — 단독 화면(같은 패널). 기본 OFF: NEXT_PUBLIC_PAPER_MOTION_ENABLED=1 이 아니면 404.
import { notFound } from "next/navigation";

import PaperMotionPanel from "@/components/PaperMotionPanel";

export default async function PaperMotionPage(props: { params: Promise<{ paperId: string }> }) {
  if (process.env.NEXT_PUBLIC_PAPER_MOTION_ENABLED !== "1") notFound();
  const { paperId } = await props.params;
  return (
    <main style={{ padding: 16 }}>
      <h1 style={{ fontSize: 18 }}>논문 2.5D 모션</h1>
      <PaperMotionPanel paperId={paperId} />
    </main>
  );
}
