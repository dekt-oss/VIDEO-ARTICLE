# build.py 가 exec 로 읽는 장면 정의(시바스 리갈 18년 미즈나라). 부품(photo·chip·pop·W·C …)은 build.py 것을 쓴다.

# ===================== s01 훅 — 일본에서 사 오면 돈 버는 위스키 / 대세 미즈나라, 유명해지기 전에 =====================
sid, l = 's01', L('s01')
body = photo('h1', 'hero', 84, 456, 386, 466, scale=1.0, tag='시바스 리갈 18년 미즈나라', tagpos='bl')
# 운영자 지시(2026-12-01): 헤더와 같은 말을 반복하지 않는다 → 오른쪽은 '왜 돈이 되나'를 숫자로(가격 미리보기, s02 와 같은 값)
body += f'''<div id="s01-pv" class="card" style="left:520px;top:466px;width:480px;height:236px">
    <div style="position:absolute;left:28px;top:20px;font-weight:700;font-size:32px;color:#6B7583">한국 <span style="font-family:'Wanted Sans';font-weight:800;font-size:46px;text-decoration:line-through;text-decoration-thickness:5px;text-decoration-color:{TOMATO}">19만 원대</span></div>
    <div style="position:absolute;left:28px;top:98px;font-weight:800;font-size:34px;color:{TOMATO}">일본 <span style="font-family:'Wanted Sans';font-size:76px;letter-spacing:-0.03em;color:{NAVY}">9천 엔</span> 안팎</div>
  </div>
  {chip('s01-q1', '요즘 대세 미즈나라', 520, 732, 'c-yel', 40)}
  <div id="s01-st" style="position:absolute;left:520px;top:826px;opacity:0;transform:rotate(-5deg)">
    <div style="border:7px solid {TOMATO};border-radius:18px;padding:6px 24px;font-family:'Wanted Sans';font-weight:800;font-size:54px;color:{TOMATO};background:rgba(255,248,238,0.92);white-space:nowrap">유명해지기 전에!</div>
  </div>'''
js = [f'tl.to("#h1-cam", {{ scale: 0.97, duration: {SCENE[sid][1]:.2f}, ease: "none" }}, 0);',   # 가격 카드는 첫 프레임부터(썸네일)
      f'tl.fromTo("#s01-pv", {{ scale: 1 }}, {{ scale: 1.06, duration: 0.2, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "0% 50%" }}, {l(W(0, "돈")):.3f});',
      pop('#s01-q1', l(W(1, '대세인'))),
      f'tl.fromTo("#s01-st", {{ scale: 2.2, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "power4.in" }}, {l(W(1, "유명해지기")) - 0.1:.3f});']
sfx('pop', W(0, '돈')); sfx('pop', W(1, '대세인')); sfx('impact-bass-2', W(1, '유명해지기') + 0.18, 0.3)
out_html[sid] = scene_html(sid, body, js)

# ===================== s02 가격 — 한국 vs 일본 =====================
sid, l = 's02', L('s02')
PRICE = lambda pid, x, flag, price, sub, col: f'''<div id="{pid}" class="card" style="left:{x}px;top:600px;width:420px;height:330px;opacity:0;border-color:{col}">
    <div style="position:absolute;left:0;right:0;top:26px;text-align:center;font-weight:800;font-size:40px;color:{col}">{flag}</div>
    <div style="position:absolute;left:0;right:0;top:96px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:{86 if len(price) < 9 else 74}px;letter-spacing:-0.03em;color:{NAVY}">{price}</div>
    <div style="position:absolute;left:0;right:0;top:222px;text-align:center;font-weight:600;font-size:30px;line-height:1.35;color:#6B7583">{sub}</div>
  </div>'''
body = f'''{chip('s02-n', '시바스 리갈 18년 미즈나라', 540, 470, 'c-yel', 44, True)}
  {PRICE('s02-kr', 80, '한국', '193,900원', '700ml · 케이스 포함<br>국내 판매가 예', '#4B5568')}
  {PRICE('s02-jp', 560, '일본', '8,850엔~', '700ml · 세금 포함<br>9,980엔까지(판매처별)', TOMATO)}
  <div id="s02-nt" class="note" style="left:0;width:1080px;text-align:center;top:950px;opacity:0">2026.11.30 온라인 조회 · 판매처·시점마다 다름</div>'''
js = [pop('#s02-n', l(W(2, '시바스'))),
      slide_in('#s02-kr', l(W(2, '한국에선')), -140),
      slide_in('#s02-jp', l(W(2, '일본에선')), 140),
      f'tl.set("#s02-nt", {{ opacity: 1 }}, {l(W(2, "한국에선")):.3f});',
      f'tl.to("#s02-kr", {{ opacity: 0.6, scale: 0.96, duration: 0.3, transformOrigin: "50% 50%" }}, {l(W(2, "안팎이에요")):.3f});',
      f'tl.to("#s02-jp", {{ scale: 1.06, duration: 0.3, ease: "back.out(2)", transformOrigin: "100% 50%" }}, {l(W(2, "안팎이에요")):.3f});']
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('pop', W(2, '시바스')); sfx('click-soft', W(2, '한국에선')); sfx('click-soft', W(2, '일본에선'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s03 근본 스카치 — 한 번쯤 들어본 이름 / 스코틀랜드 200년+ =====================
sid, l = 's03', L('s03')
t4 = l(C(4, 0))
body = f'''<div id="s03-big" style="position:absolute;left:0;top:560px;width:1080px;text-align:center;opacity:0">
    <div style="font-family:'Wanted Sans';font-weight:800;font-size:128px;letter-spacing:-0.02em;color:{GOLD_T};text-shadow:0 6px 0 rgba(0,0,0,0.35)">CHIVAS REGAL</div>
  </div>
  {chip('s03-q', '한 번쯤 들어본 그 이름', 540, 760, 'c-cream', 44, True)}'''
body += photo('ds', 'distillery', 248, 456, 583, 394, scale=1.0, tag='스코틀랜드 증류소 · 제조사 이미지', tagpos='bl')
body += f'''{chip('s03-c1', '스코틀랜드', 90, 884, 'c-cream', 40)}
  {chip('s03-c2', '200년+', 400, 884, 'c-yel', 40)}
  {chip('s03-c3', '근본 스카치', 640, 878, 'c-tom', 48)}'''
js = [fade_in('#s03-big', l(W(3, '시바스')), 30),
      pop('#s03-q', l(W(3, '이름은'))),
      out(['#s03-big', '#s03-q'], t4 - 0.25, 0.22),
      f'tl.set("#ds", {{ opacity: 0 }}, 0);', fade_in('#ds', t4 - 0.05, 30),
      f'tl.to("#ds-cam", {{ scale: 0.96, x: "+=8", duration: 4, ease: "none" }}, {t4:.3f});',
      pop('#s03-c1', l(W(4, '스코틀랜드에서'))), pop('#s03-c2', l(W(4, '200년'))),
      pop('#s03-c3', l(W(4, '근본')), -3)]
sfx('pop', W(3, '시바스')); sfx('whoosh', C(4, 0)); sfx('pop', W(4, '스코틀랜드에서')); sfx('pop', W(4, '200년'))
sfx('impact-bass-1', W(4, '근본') + 0.1, 0.25)
out_html[sid] = scene_html(sid, body, js)

# ===================== s04 2020 일본 한정 — 18년+ 원액 → 미즈나라 통 마무리 =====================
sid, l = 's04', L('s04')
body = photo('lb', 'label', 84, 450, 390, 546, scale=0.9, focus=(208, 300), tag='제조사 제품 이미지', tagpos='bl',
             boxes=[('b1', 258, 266, 84, 126, 6), ('b2', 58, 344, 66, 68, 5)])
body += f'''<div id="s04-y" class="year" style="left:530px;top:452px;font-size:140px;opacity:0">2020</div>
  {chip('s04-c1', '일본 한정 출시', 530, 612, 'c-tom', 46)}
  <div id="s04-nt" class="note" style="left:534px;top:700px;opacity:0">2020년 1월 발매(제조사 판매 문구)</div>
  {chip('s04-c2', '18년+ 원액', 530, 760, 'c-cream', 40)}
  <svg id="s04-arr" style="position:absolute;left:770px;top:762px;width:70px;height:56px;opacity:0" viewBox="0 0 70 56"><path d="M6 28 L56 28 M38 10 L60 28 L38 46" fill="none" stroke="{YEL}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>
  {chip('s04-c3', '미즈나라 통 마무리', 530, 850, 'c-yel', 40)}
  {chip('s04-c4', '水楢 = 미즈나라', 530, 936, 'c-navy', 32)}'''
js = [fade_in('#lb', 0.05, 30),
      pop('#s04-y', l(W(5, '2020년'))),
      pop('#s04-c1', l(W(5, '일본만을')), -2), f'tl.set("#s04-nt", {{ opacity: 1 }}, {l(W(5, "일본만을")) + 0.2:.3f});',
      slide_in('#s04-c2', l(W(6, '18년')), 120),
      f'tl.fromTo("#s04-arr", {{ opacity: 0, x: -14 }}, {{ opacity: 1, x: 0, duration: 0.3 }}, {l(W(6, "마지막에")):.3f});',
      pop('#s04-c3', l(W(6, '미즈나라'))),
      cam('lb', 300, 330, 1.0, l(W(6, '참나무')) - 0.1, 0.9),
      pop('#s04-c4', l(W(6, '통에')))] + hl('#lb-b1', l(W(6, '미즈나라'))) + hl('#lb-b2', l(W(6, '미즈나라')) + 0.2) + [
      cam('lb', 208, 300, 0.9, l(W(6, '재웠죠')), 0.8)]
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('pop', W(5, '2020년')); sfx('pop', W(5, '일본만을'))
sfx('click-soft', W(6, '18년')); sfx('pop', W(6, '미즈나라')); sfx('click-soft', W(6, '통에'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s05 귀한 통 — 200~250년 나무, 잘 샘 / 맛·향 ↑ 찾는 사람 ↑ =====================
sid, l = 's05', L('s05')
t8 = l(C(8, 0))
body = photo('ok', 'oak', 248, 456, 583, 394, scale=1.0, tag='미즈나라 나무 · 통 만드는 장인', tagpos='bl')
body += photo('bl', 'blender', 248, 456, 583, 394, scale=1.0, tag='블렌더의 시향', tagpos='bl')
body += f'''{chip('s05-c1', '평균 200~250년 된 나무', 70, 878, 'c-cream', 36)}
  {chip('s05-c2', '잘 샌다', 560, 878, 'c-dim', 36)}
  {chip('s05-c3', '귀한 통', 780, 870, 'c-tom', 46)}
  {chip('s05-d1', '맛 · 향 ↑', 150, 878, 'c-yel', 44)}
  {chip('s05-d2', '찾는 사람 ↑', 560, 878, 'c-tom', 44)}'''
js = [fade_in('#ok', 0.05, 30), f'tl.set("#bl", {{ opacity: 0 }}, 0);',
      f'tl.to("#ok-cam", {{ scale: 0.96, x: "-=10", duration: 6, ease: "none" }}, 0.05);',
      pop('#s05-c1', l(W(7, '200년'))), pop('#s05-c2', l(W(7, '새서'))), pop('#s05-c3', l(W(7, '귀한')), 3),
      out(['#s05-c1', '#s05-c2', '#s05-c3'], t8 - 0.25, 0.2),
      f'tl.to("#ok", {{ opacity: 0, duration: 0.3 }}, {t8 - 0.1:.3f});', fade_in('#bl', t8 - 0.1, 0, 0.35),
      f'tl.to("#bl-cam", {{ scale: 0.96, duration: 5, ease: "none" }}, {t8:.3f});',
      pop('#s05-d1', l(W(8, '끌어올려'))), pop('#s05-d2', l(W(8, '늘고')))]
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('pop', W(7, '200년')); sfx('click-soft', W(7, '새서')); sfx('pop', W(7, '귀한'))
sfx('whoosh', C(8, 0)); sfx('pop', W(8, '끌어올려')); sfx('pop', W(8, '늘고'))
out_html[sid] = scene_html(sid, body, js)

# ===================== s06 향 · 맛 · 여운 =====================
sid, l = 's06', L('s06')
COLS = [('nose', '향', 70, 9, [('꿀', '꿀이랑'), ('잘 익은 사과', '사과'), ('바닐라', '바닐라에'), ('시나몬', '시나몬까지')]),
        ('pal', '맛', 390, 10, [('살구잼', '살구잼이랑'), ('초콜릿 생강', '초콜릿'), ('크리미한 토피', '토피가')]),
        ('fin', '여운', 710, 11, [('은은한 나무 향', '나무'), ('달콤한 스파이스', '스파이스가'), ('길게 남는다', '길게')])]
body = ''
js = []
for cid, head, x, k, items in COLS:
    body += f'''<div id="s06-{cid}" class="card" style="left:{x}px;top:452px;width:300px;height:470px;opacity:0">
    <div style="position:absolute;left:0;right:0;top:18px;text-align:center;font-family:'Wanted Sans';font-weight:800;font-size:56px;color:{NAVY}">{head}</div>
  </div>'''
    t0 = l(C(k, 0))
    js += [fade_in(f'#s06-{cid}', t0 - 0.1, 30),
           f'tl.to("#s06-{cid}", {{ borderColor: "{TOMATO}", duration: 0.2 }}, {t0:.3f});',
           f'tl.to("#s06-{cid}", {{ borderColor: "{INK}", duration: 0.2 }}, {END(k):.3f});' if k < 11 else '']
    for j, (txt, wd) in enumerate(items):
        body += chip(f's06-{cid}{j}', txt, x + 150, 556 + j * 86, 'c-yel' if j % 2 == 0 else 'c-cream', 30, True)
        js.append(pop(f'#s06-{cid}{j}', l(W(k, wd))))
        sfx('pop', W(k, wd))
body += chip('s06-hb', '하이볼로도 OK', 540, 940, 'c-tom', 36, True)
js.append(pop('#s06-hb', l(W(11, '하이볼로')), -2))
sfx('whoosh-short', SCENE[sid][0] + 0.05); sfx('click-soft', W(11, '하이볼로'))
out_html[sid] = scene_html(sid, body, [j for j in js if j])

# ===================== s07 일본 특산품 등극? + 좋아요·팔로우 + 술째리고 앱 =====================
sid, l = 's07', L('s07')
body = photo('h7', 'hero', 84, 456, 386, 466, scale=1.0, tag='시바스 리갈 18년 미즈나라', tagpos='bl')
body += f'''{chip('s07-c1', '한국보다 훨씬 싸게', 520, 500, 'c-cream', 42)}
  <div id="s07-st" style="position:absolute;left:520px;top:600px;opacity:0;transform:rotate(-6deg)">
    <div style="border:7px solid {GOLD_T};border-radius:18px;padding:8px 22px;font-family:'Wanted Sans';font-weight:800;font-size:60px;line-height:1.15;color:{GOLD_T};background:rgba(14,21,37,0.85);white-space:nowrap;text-align:center">일본 특산품<br>등극?</div>
  </div>
  {chip('s07-lk', '♥ 좋아요', 520, 820, 'c-tom', 44)}
  {chip('s07-fl', '+ 팔로우', 780, 820, 'c-yel', 44)}
  <div id="s07-logo" style="position:absolute;left:0;top:448px;width:1080px;height:548px;opacity:0">
    <img src="assets/brand/sooljjerigo-logo-dark.png" style="position:absolute;left:406px;top:150px;width:268px;height:84px" alt="술째리고">
    <div style="position:absolute;left:0;right:0;top:262px;text-align:center;font-weight:800;font-size:40px;color:{CREAM}">술 가격 검색은 <span style="color:{GOLD_T}">술째리고 앱</span></div>
    <div style="position:absolute;left:0;right:0;top:330px;text-align:center;font-weight:600;font-size:28px;color:#C3CCDD">술째리고 위스키 EP.01 · 시바스 리갈 18년 미즈나라</div>
  </div>'''
t_app = l(W(13, '술째리고'))
js = [fade_in('#h7', 0.05, 30),
      pop('#s07-c1', l(W(12, '훨씬'))),
      f'tl.fromTo("#s07-st", {{ scale: 2.0, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.28, ease: "power4.in" }}, {l(W(12, "특산품이")) - 0.1:.3f});',
      out(['#s07-c1', '#s07-st'], l(C(13, 0)) - 0.2, 0.2),
      pop('#s07-lk', l(W(13, '좋아요랑'))), pop('#s07-fl', l(W(13, '팔로우'))),
      out(['#h7', '#s07-lk', '#s07-fl'], t_app - 0.25, 0.22),
      f'tl.fromTo("#s07-logo", {{ opacity: 0, y: 20 }}, {{ opacity: 1, y: 0, duration: 0.35, ease: "expo.out" }}, {t_app:.3f});']
sfx('pop', W(12, '훨씬')); sfx('impact-bass-2', W(12, '특산품이') + 0.18, 0.3)
sfx('pop', W(13, '좋아요랑')); sfx('pop', W(13, '팔로우')); sfx('click-soft', W(13, '술째리고'))
out_html[sid] = scene_html(sid, body, js)
