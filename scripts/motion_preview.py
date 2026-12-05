"""모션그래픽 지시서를 로컬에서 렌더해 본다(그림 API 0원 — 음성은 제미나이 TTS 편당 몇 센트, 조립은 HyperFrames).

사용:
  python -m scripts.motion_preview tests/fixtures/motion_usedcar.json            # 정규화→렌더
  python -m scripts.motion_preview <fixture.json> --build-only                    # HTML 만(렌더 X)
  python -m scripts.motion_preview --directive <report_directive_id>              # 저장된 지시서(DB 읽기만)
  python -m scripts.motion_preview --form haru --normalize-only tests/fixtures/motion_haru_eugene.json
                                                    # 정규화 결과만 출력(LLM·TTS·렌더 없음). 대화형 조립은 D2
결과: outputs/motion_preview/<이름>/final.mp4
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine import config
from engine.motion import build, schema


def show(d: dict) -> None:
    """정규화 결과: 컷·화자·대사·경고·표지."""
    for c in d.get("cuts") or []:
        m = c.get("motion") or {}
        print(f"컷 {c.get('cut_no')} [{m.get('template')}] {m.get('source') or ''}")
        for ln in c.get("lines") or [{"who": "narrator", "text": c.get("narration_ko")}]:
            print(f"  {ln['who']}: {ln['text']}")
    header = d.get("header") or {}
    print("경고:", header.get("mode_warnings") or "없음")
    if schema.is_haru(d):
        print("표지:", json.dumps(header.get("cover"), ensure_ascii=False, indent=1))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("fixture", nargs="?")
    ap.add_argument("--directive")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--form", choices=("motion", config.MOTION_FORM_HARU), default="motion")
    ap.add_argument("--normalize-only", action="store_true", help="정규화 결과만 출력하고 끝(TTS·렌더 없음)")
    a = ap.parse_args()
    if a.directive:
        from engine import report_db
        from engine.report_render import motion_meta
        d = report_db.get_report_directive(a.directive) or {}
        meta, name = motion_meta(d), a.directive[:8]
    else:
        fx = json.loads(Path(a.fixture).read_text(encoding="utf-8"))
        form = config.MOTION_FORM_HARU if a.form == config.MOTION_FORM_HARU else None
        d = schema.normalize_motion_directive(fx["directive"], fx.get("fact_sheet"), fx.get("broker", ""), form=form)
        meta, name = fx.get("meta") or {}, Path(a.fixture).stem
    if a.normalize_only or schema.is_haru(d):
        show(d)
        if a.normalize_only:
            return
        # 지금 build 는 내레이터 1명뿐 — 대화형을 넘기면 음성값만 나가고 틀린 영상이 된다.
        raise SystemExit("대화형 조립은 D2 — 지금은 --normalize-only 만 됩니다.")
    print("경고:", d["header"]["mode_warnings"] or "없음")
    out = Path("outputs/motion_preview") / name
    out.mkdir(parents=True, exist_ok=True)
    if a.build_only:
        info = build.build_project(d, out / "motion_proj", meta)
        print(json.dumps(info, ensure_ascii=False)[:600]); return
    r = build.render(d, str(out), meta)
    print(json.dumps({k: v for k, v in r.items() if k != "cut_map"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
