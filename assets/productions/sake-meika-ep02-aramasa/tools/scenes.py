"""아라마사 편 장면 6개(build.py 가 exec 한다 — 하이볼 build.py 의 헬퍼·시간표를 그대로 쓴다).
hook(삼대장?·GetNavi) · no6(No.6·6호·생주) · why(맛·추첨·웃돈) · jobs(스티브 잡스) · story(사토 유스케 위기→선택→결과) · end(앱 녹화)."""
out = {}
FIRE = '🔥'


def world(p, seed):
    return f'<svg class="world" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg">{defs(p)}{bar_bg(p, seed)}</svg>'


def wrap(w, p, html, js):
    out[w] = scene(w, f'<style>{ADD_CSS}</style><div id="{p}-world-wrap" class="wwrap">{world(p, SEED[w])}{html}</div>', '\n    '.join(js))


# ===================== thumb — 맨 앞 0.5초: deliver/thumbnail.jpg 그대로(cover.py 가 복사) =====================
out['thumb'] = scene('thumb', '<div style="position:absolute; inset:0; background:#120804;"><img id="th-p0" src="assets/img/thumb_cover.jpg" style="position:absolute; left:0; top:0; width:1080px; height:1920px; object-fit:cover;" alt=""></div>',
                     'tl.set(["#th-p0"], { opacity: 1 }, 0);')

SEED = {'hook': 3, 'no6': 5, 'why': 7, 'jobs': 9, 'story': 4, 'end': 3}
GOLD_B = 'border-color:#B45309; color:#B45309;'

# ===================== hook — 삼대장? → 잡지가 꼽은 명주(주욘다이·아라마사) → 왜 매니아? (대사 0~2) =====================
b = BT['hook']; p = 'hk'
html = (boom('hk-q', '사케 삼대장?', 540, 620, 100, YEL)
        + card('hk-ju', 300, 470, 380, '주욘다이', '十四代 · 야마가타', f'border-color:{GOLD};')
        + app('hk-ar', 'no6s', 770, 400, 300, 390, 4)
        + chip_at('hk-c', '「흐름을 바꾼 명주 6선」', 540, 380, 'font-size:34px;')
        + src('hk-s', '출처: GetNavi (2016.5.15) · 앱 화면: 술째리고', 540, 815)
        + boom('hk-w', '왜 열광할까?', 540, 620, 100, PINK))
js = [BLUR_IN.format(p), pop('#hk-q', b[0] + 0.5, -4), out_(['#hk-q'], b[1] - 0.1, 0.12),
      pop('#hk-c', b[1] + 0.1), fade_in('#hk-s', b[1] + 0.3),
      card_in('#hk-ju', b[1] + dur('hook', 1) * 0.45, 'x: -300', -3), card_in('#hk-ar', b[1] + dur('hook', 1) * 0.6, 'x: 300', 4),
      out_(['#hk-c', '#hk-s', '#hk-ju', '#hk-ar'], b[2] - 0.1, 0.12), pop('#hk-w', b[2] + 0.2, 3)]
wrap('hook', p, html, js)

# ===================== no6 — No.6 병 셋 → 6 = 6호 효모 → 가열 살균 2번 vs 0번 → 갓 짠 신선·냉장 (대사 3~8) =====================
b = BT['no6']; p = 'n6'
N6 = [('no6r', 280, -5), ('no6s', 540, 0), ('no6x', 800, 5)]
heat = lambda n: ''.join(f'<span style="font-size:44px;">{FIRE}</span>' for _ in range(n)) or '<b style="color:#1D4ED8; font-size:44px;">0번</b>'
html = (''.join(app(f'n6-a{k}', n, cx, 400, 250, 324, r) for k, (n, cx, r) in enumerate(N6))
        + boom('n6-no', 'No.6', 540, 805, 110, YEL)
        + src('n6-s', '술째리고 앱 화면', 540, 360)
        + card('n6-six', 540, 430, 640, '6 = 6호 효모', '이 양조장에서 나온<br>가장 오래된 협회 효모', f'border-color:{GOLD};')
        + boom('n6-q', '생주?', 540, 620, 110, PINK)
        + card('n6-h1', 300, 430, 400, '보통 사케', f'가열 살균<br>{heat(2)}', f'border-color:{TOMATO};')
        + card('n6-h0', 780, 430, 380, '생주', f'가열 살균<br>{heat(0)}', f'border-color:{COLD};')
        + chip_at('n6-f', '갓 짠 듯 신선', 300, 470, f'font-size:38px; {GOLD_B}')
        + chip_at('n6-c', '❄ 냉장 필수', 780, 470, f'font-size:38px; border-color:{COLD}; color:{COLD};'))
d3, d7 = dur('no6', 0), dur('no6', 4)
js = [BLUR_IN.format(p), fade_in('#n6-s', b[0]),
      *[card_in(f'#n6-a{k}', b[0] + d3 * f, 'y: 160', r) for k, ((n, cx, r), f) in enumerate(zip(N6, (0.0, 0.2, 0.4)))],
      pop('#n6-no', b[0] + d3 * 0.55, -3),
      f'tl.to("#n6-no", {{ scale: 1.15, duration: 0.15, yoyo: true, repeat: 1 }}, {round(b[1] + 0.3, 2)});',
      out_(['#n6-a0', '#n6-a1', '#n6-a2', '#n6-no', '#n6-s'], b[2] - 0.1, 0.12),
      card_in('#n6-six', b[2] + dur('no6', 2) * 0.4),
      out_(['#n6-six'], b[3] - 0.1, 0.12), pop('#n6-q', b[3] + 0.1, 4), out_(['#n6-q'], b[4] - 0.1, 0.12),
      card_in('#n6-h1', b[4] + 0.1, 'x: -300', -3), card_in('#n6-h0', b[4] + d7 * 0.6, 'x: 300', 3),
      out_(['#n6-h1', '#n6-h0'], b[5] - 0.1, 0.12),
      pop('#n6-f', b[5] + 0.2, -3), pop('#n6-c', b[5] + dur('no6', 5) * 0.55, 3)]
wrap('no6', p, html, js)

# ===================== why — 맛 칩 셋 → 추첨·웃돈(앱 가격 화면) (대사 9~10) =====================
b = BT['why']; p = 'wy'
TASTE = [('톡 터지는 기포', 300, 400, -4), ('새콤달콤', 780, 470, 4), ('“와인 같다”', 540, 600, -2)]
html = (''.join(chip_at(f'wy-t{k}', t, cx, top, f'font-size:44px; {GOLD_B}') for k, (t, cx, top, r) in enumerate(TASTE))
        + src('wy-s', '출처: sake-love · sipory 시음 평', 540, 815)
        + app('wy-pr', 'no6s_price', 360, 380, 400, 400, -3)
        + card('wy-lot', 800, 420, 340, '추첨', '정가 2~3천 엔<br>→ <b style="color:#DC2626">몇 배 웃돈</b>', f'border-color:{TOMATO};')
        + src('wy-s2', '정가: 사케카이토리 · 판매가: 술째리고 앱(12/1 확인)', 540, 815))
d9 = dur('why', 0)
js = [BLUR_IN.format(p), fade_in('#wy-s', b[0] + 0.2),
      *[pop(f'#wy-t{k}', b[0] + d9 * f, r) for k, ((t, cx, top, r), f) in enumerate(zip(TASTE, (0.15, 0.5, 0.75)))],
      out_(['#wy-t0', '#wy-t1', '#wy-t2', '#wy-s'], b[1] - 0.1, 0.12),
      card_in('#wy-lot', b[1] + 0.1, 'x: 300', 3), card_in('#wy-pr', b[1] + dur('why', 1) * 0.5, 'x: -300', -3), fade_in('#wy-s2', b[1] + dur('why', 1) * 0.5)]
wrap('why', p, html, js)

# ===================== jobs — 사케계의 스티브 잡스 → 실제 별명(닛케이) (대사 11~12) =====================
b = BT['jobs']; p = 'jb'
html = (boom('jb-q', '사케계의 스티브 잡스?', 540, 620, 78, YEL)
        + card('jb-n', 540, 440, 720, '日本酒界の<br>スティーブ・ジョブズ', '“사케계의 스티브 잡스”라 불린다', f'border-color:{GOLD};')
        + src('jb-s', '출처: 닛케이 비즈니스 (2020.10.28)', 540, 815))
js = [BLUR_IN.format(p), pop('#jb-q', b[0] + 0.4, -3), out_(['#jb-q'], b[1] - 0.1, 0.12),
      card_in('#jb-n', b[1] + 0.1), fade_in('#jb-s', b[1] + 0.3)]
wrap('jobs', p, html, js)

# ===================== story — 누구? → 사토 유스케 2007 → 이미지 주범 → 끊고 6호 → 병 → 반응 → 흑자 → 업계 기준 (대사 13~20) =====================
b = BT['story']; p = 'st'
html = (boom('st-q', '누구?', 540, 620, 120, PINK)
        + card('st-who', 540, 400, 660, '8대째 사토 유스케', '2007년 · 전직 도쿄 기자', f'border-color:{GOLD};')
        + chip_at('st-debt', '빚더미 양조장으로 귀향', 540, 650, f'font-size:38px; border-color:{TOMATO}; color:{TOMATO};')
        + card('st-img', 540, 420, 640, '사케 이미지 ↓', '주범: <b style="color:#DC2626">알코올 섞은 술</b>', f'border-color:{TOMATO};')
        + card('st-c1', 300, 420, 400, '① 알코올 첨가', '<b style="color:#DC2626; font-size:56px;">✕</b>', f'border-color:{TOMATO};')
        + card('st-c2', 780, 420, 380, '② 6호 효모', '단종 위기<br>→ <b style="color:#B45309">다시 주인공</b>', f'border-color:{GOLD};')
        + card('st-c3', 540, 420, 640, '③ 병 디자인', '일부러 <b style="color:#7C3AED">사케 같지 않게</b>', f'border-color:{MIX};')
        + boom('st-r', '반응은?', 540, 620, 110, YEL)
        + chip_at('st-odd', '“이상한 놈” 취급', 540, 380, f'font-size:38px; border-color:{GREY}; color:#475569;')
        + chip_at('st-young', '사케 피하던 젊은 층 ♥', 540, 500, f'font-size:38px; border-color:{PINK}; color:#BE185D;')
        + boom('st-plus', '흑자 전환!', 540, 660, 96, YEL)
        + boom('st-std', '업계의 기준', 540, 600, 110, YEL)
        + src('st-s', '출처: 닛케이 · SAKETIMES · Minimal · Discover Japan · jcci', 540, 815))
d14, d19 = dur('story', 1), dur('story', 6)
js = [BLUR_IN.format(p), pop('#st-q', b[0] + 0.1, 3), out_(['#st-q'], b[1] - 0.1, 0.12),
      card_in('#st-who', b[1] + 0.1), fade_in('#st-s', b[1] + 0.3), pop('#st-debt', b[1] + d14 * 0.4, -2),
      out_(['#st-who', '#st-debt'], b[2] - 0.1, 0.12),
      card_in('#st-img', b[2] + 0.1), out_(['#st-img'], b[3] - 0.1, 0.12),
      card_in('#st-c1', b[3] + 0.1, 'x: -300', -3), card_in('#st-c2', b[3] + dur('story', 3) * 0.45, 'x: 300', 3),
      out_(['#st-c1', '#st-c2'], b[4] - 0.1, 0.12), card_in('#st-c3', b[4] + 0.1),
      out_(['#st-c3'], b[5] - 0.1, 0.12), pop('#st-r', b[5] + 0.1, -3), out_(['#st-r'], b[6] - 0.1, 0.12),
      pop('#st-odd', b[6] + 0.1), pop('#st-young', b[6] + d19 * 0.4, 2), pop('#st-plus', b[6] + d19 * 0.8, -3),
      out_(['#st-odd', '#st-young', '#st-plus'], b[7] - 0.1, 0.12), pop('#st-std', b[7] + 0.2, -2)]
wrap('story', p, html, js)

# ===================== end — 앱 검색 녹화 → 좋아요·팔로우 (대사 21~22) =====================
b = BT['end']; p = 'en'
HEART = '<svg width="44" height="40" viewBox="-42 -38 84 64"><path d="M0 22 C-34 0 -40 -26 -20 -34 C-8 -38 0 -28 0 -20 C0 -28 8 -38 20 -34 C40 -26 34 0 0 22 Z" fill="#fff"/></svg>'
PILL = "opacity:0; display:inline-flex; align-items:center; gap:14px; border:5px solid " + INK + "; border-radius:999px; padding:12px 34px; font-family:'Wanted Sans'; font-weight:800; font-size:50px;"
PH = 800; PW, PT = round(PH * 1040 / 1444), 215 - DY
# 강조 상자: 녹화 마지막 정지 화면의 판매처별 가격 4줄(1040x1444 중 y 800~1390)
html = (f'''<div id="en-ph" style="position:absolute; left:{540 - PW // 2}px; top:{PT}px; width:{PW}px; height:{PH}px; border:6px solid {INK}; border-radius:34px; overflow:hidden; background:#fff; box-shadow:0 14px 0 rgba(0,0,0,0.35); opacity:0;">
      <video id="en-vid" class="clip" src="{APP_VID}" data-start="{b[0]}" data-duration="{APP_VID_SEC}" data-track-index="0" muted playsinline style="width:100%; height:100%; object-fit:cover; display:block;"></video>
      <div style="position:absolute; left:0; right:0; bottom:14px; display:flex; justify-content:center;"><span id="en-lb" class="src" data-layout-ignore style="position:static; background:rgba(14,26,43,0.78); color:#fff;">술째리고 앱 실제 화면</span></div>
      <div id="en-hl" style="position:absolute; left:{round(PW * 0.03)}px; top:{round(PH * 0.55)}px; width:{round(PW * 0.94)}px; height:{round(PH * 0.41)}px; border:6px solid {TOMATO}; border-radius:18px; opacity:0;"></div></div>'''
        + f'''<div style="position:absolute; left:90px; top:520px; width:900px; display:flex; justify-content:center; gap:26px;">
      <div id="en-like" style="{PILL} background:#E5484D; color:#fff;">{HEART}좋아요</div>
      <div id="en-follow" style="{PILL} background:#fff; color:{INK};">+ 팔로우</div></div>''')
d22 = dur('end', 1)
js = [BLUR_IN.format(p),
      f'tl.fromTo("#en-ph", {{ opacity: 0, y: 80, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.3, ease: "back.out(1.4)" }}, {round(b[0] - 0.05, 2)});',
      fade_in('#en-lb', b[0] + 0.2),
      f'tl.fromTo("#en-hl", {{ opacity: 0, scale: 1.15 }}, {{ opacity: 1, scale: 1, duration: 0.25, ease: "back.out(2)" }}, {round(b[0] + APP_FREEZE + 0.1, 2)});',
      out_(['#en-ph', '#en-lb'], b[1] - 0.2, 0.15),
      pop('#en-like', round(b[1] + d22 * 0.3, 2), -3), pop('#en-follow', round(b[1] + d22 * 0.45, 2), 3),
      f'tl.to("#en-like", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d22 * 0.3 + 0.6, 2)});',
      f'tl.to("#en-follow", {{ scale: 0.88, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.inOut" }}, {round(b[1] + d22 * 0.45 + 0.6, 2)});']
wrap('end', p, html, js)

S = STARTS
bh, bn, bw, bj, bs, be = BT['hook'], BT['no6'], BT['why'], BT['jobs'], BT['story'], BT['end']
SFX = [('whisky/stamp', S['thumb'] + 0.02), ('whisky/swish', S['hook']), ('pop', S['hook'] + bh[0] + 0.5), ('click-soft', S['hook'] + bh[1] + 0.1),
       ('whisky/swish', S['hook'] + bh[1] + dur('hook', 1) * 0.45), ('whisky/swish', S['hook'] + bh[1] + dur('hook', 1) * 0.6), ('pop', S['hook'] + bh[2] + 0.2),
       ('whisky/swish', S['no6']), *[('whisky/swish', S['no6'] + bn[0] + dur('no6', 0) * f) for f in (0.0, 0.2, 0.4)],
       ('pop', S['no6'] + bn[0] + dur('no6', 0) * 0.55), ('whisky/shine', S['no6'] + bn[2] + dur('no6', 2) * 0.4),
       ('pop', S['no6'] + bn[3] + 0.1), ('whisky/swish', S['no6'] + bn[4] + 0.1), ('whisky/swish', S['no6'] + bn[4] + dur('no6', 4) * 0.6),
       ('sake/fizz', S['no6'] + bn[5] + 0.2), ('sake/ice', S['no6'] + bn[5] + dur('no6', 5) * 0.55),
       ('whisky/swish', S['why']), *[('click-soft', S['why'] + bw[0] + dur('why', 0) * f) for f in (0.15, 0.5, 0.75)],
       ('whisky/swish', S['why'] + bw[1] + 0.1), ('whisky/coin', S['why'] + bw[1] + dur('why', 1) * 0.5),
       ('whisky/swish', S['jobs']), ('pop', S['jobs'] + bj[0] + 0.4), ('whisky/shine', S['jobs'] + bj[1] + 0.1),
       ('whisky/swish', S['story']), ('pop', S['story'] + bs[0] + 0.1), ('whisky/swish', S['story'] + bs[1] + 0.1),
       ('whisky/swish', S['story'] + bs[2] + 0.1), ('sake/buzzer', S['story'] + bs[3] + 0.3), ('whisky/swish', S['story'] + bs[3] + dur('story', 3) * 0.45),
       ('whisky/swish', S['story'] + bs[4] + 0.1), ('pop', S['story'] + bs[5] + 0.1), ('click-soft', S['story'] + bs[6] + 0.1),
       ('click-soft', S['story'] + bs[6] + dur('story', 6) * 0.4), ('whisky/coin', S['story'] + bs[6] + dur('story', 6) * 0.8), ('whisky/shine', S['story'] + bs[7] + 0.2),
       ('whisky/swish', S['end']), ('whisky/tap', S['end'] + be[0] + 0.2), ('whisky/tap', S['end'] + be[0] + 2.6), ('whisky/shine', S['end'] + be[0] + APP_FREEZE + 0.1)]
