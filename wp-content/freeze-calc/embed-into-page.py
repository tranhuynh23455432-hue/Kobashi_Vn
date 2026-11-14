#!/usr/bin/env python3
"""
Nhúng (hoặc cập nhật) công cụ ước tính thời gian cấp đông & công suất lạnh vào trang iERA của cả 3 ngôn ngữ.

Nguồn gốc duy nhất của công cụ là wp-content/freeze-calc/iera-freeze-widget.html. Sau khi sửa file đó, chạy lại:

    python wp-content/freeze-calc/embed-into-page.py

Script thay nội dung giữa <!-- IERA-FREEZE:START --> và <!-- IERA-FREEZE:END --> trong vi|en|ja/Iera/iera.html.
Lần chạy đầu tiên (chưa có dấu) nó chèn khối mới ngay sau khối công cụ ROI (nếu trang có),
nếu không thì ngay sau thẻ </section> của phần p-iera-showcase. Không sửa tay phần nằm giữa hai dấu.
"""
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WIDGET = ROOT / "wp-content" / "freeze-calc" / "iera-freeze-widget.html"
START, END = "<!-- IERA-FREEZE:START -->", "<!-- IERA-FREEZE:END -->"
ROI_END = "<!-- IERA-ROI:END -->"

TEXT = {
    "vi": {
        "eyebrow": "Công cụ miễn phí · Kỹ thuật",
        "title": "Tính thời gian cấp đông và công suất lạnh",
        "sub": "Nhập độ dày sản phẩm và khối lượng mỗi mẻ để ước tính thời gian cấp đông ở −65 °C và công suất lạnh cần thiết.",
        "open": "Mở công cụ",
        "close": "Thu gọn",
    },
    "en": {
        "eyebrow": "Free tool · Engineering",
        "title": "Freezing time and refrigeration capacity calculator",
        "sub": "Enter product thickness and batch weight to estimate freezing time at −65 °C and the refrigeration capacity needed.",
        "open": "Open tool",
        "close": "Close",
    },
    "ja": {
        "eyebrow": "無料ツール · 技術計算",
        "title": "凍結時間・必要冷凍能力の簡易計算",
        "sub": "製品の厚みと1バッチの処理量から、−65 ℃ での凍結時間と必要冷凍能力を概算します。",
        "open": "ツールを開く",
        "close": "閉じる",
    },
}

WRAPPER = """%(start)s
  <section class="p-iera-fz" id="iera-freeze-calc" aria-labelledby="iera-fz-title">
    <style>
      .p-iera-fz { background: #f7f8f7; padding: 0 0 44px; color: #776c66; }
      .p-iera-fz__box { max-width: 1180px; margin: 0 auto; }
      .p-iera-fz__sum { list-style: none; cursor: pointer; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 18px; background: #fff; border: 1px solid rgba(119,108,102,.14); border-radius: 18px; padding: 18px 20px 18px 18px; box-shadow: 0 1px 2px rgba(71,63,59,.04), 0 14px 36px rgba(71,63,59,.07); transition: border-color .2s, box-shadow .2s; }
      .p-iera-fz__sum::-webkit-details-marker { display: none; }
      .p-iera-fz__sum:focus-visible { outline: 3px solid rgba(86,185,201,.55); outline-offset: 3px; }
      .p-iera-fz__ico { width: 48px; height: 48px; border-radius: 14px; background: linear-gradient(145deg, #EEF7FB, #DCEEF4); color: #005BAC; display: grid; place-items: center; box-shadow: inset 0 0 0 1px rgba(0,91,172,.08); }
      .p-iera-fz__txt { min-width: 0; display: grid; gap: 3px; }
      .p-iera-fz__eyebrow { display: flex; align-items: center; gap: 10px; font: 700 11px/1.4 "Be Vietnam Pro", "Noto Sans", sans-serif; letter-spacing: .18em; text-transform: uppercase; color: #8c817b; }
      .p-iera-fz__eyebrow::before { content: ""; flex: none; width: 28px; height: 3px; border-radius: 2px; background: linear-gradient(90deg, #5DB443 0 14.28%%, #E3262B 0 28.57%%, #F5D400 0 42.85%%, #5CC3DA 0 57.14%%, #9A5BB5 0 71.42%%, #F08A24 0 85.71%%, #005BAC 0); }
      .p-iera-fz__ttl { margin: 0; font-family: "Be Vietnam Pro", "Noto Sans", sans-serif; font-size: 18px; font-weight: 800; line-height: 1.35; color: #231815; letter-spacing: 0; }
      .p-iera-fz__sub { margin: 0; font-size: 13.5px; line-height: 1.55; color: #776c66; letter-spacing: 0; }
      .p-iera-fz__state { display: inline-flex; align-items: center; gap: 10px; min-height: 42px; padding: 0 6px 0 18px; border: 1px solid rgba(119,108,102,.22); border-radius: 999px; font: 700 14px/1 "Be Vietnam Pro", "Noto Sans", sans-serif; color: #005BAC; letter-spacing: .01em; white-space: nowrap; transition: border-color .2s, background-color .2s; }
      .p-iera-fz__state::before { content: "%(open)s"; }
      .p-iera-fz__state::after { content: ""; flex: none; width: 30px; height: 30px; border-radius: 50%%; background: #005BAC url("data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='white' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%%3E%%3Cpath d='m7 10 5 5 5-5'/%%3E%%3C/svg%%3E") center / 16px no-repeat; transition: transform .25s; }
      .p-iera-fz__details[open] .p-iera-fz__state::before { content: "%(close)s"; }
      .p-iera-fz__details[open] .p-iera-fz__state::after { transform: rotate(180deg); }
      .p-iera-fz__details[open] .p-iera-fz__sum { margin-bottom: 16px; }
      @media (hover: hover) {
        .p-iera-fz__sum:hover { border-color: rgba(0,91,172,.26); box-shadow: 0 1px 2px rgba(71,63,59,.04), 0 18px 40px rgba(0,67,127,.10); }
        .p-iera-fz__sum:hover .p-iera-fz__state { border-color: #005BAC; background: #F2F8FD; }
      }
      @media (max-width: 560px) {
        .p-iera-fz__sub { display: none; }
        .p-iera-fz__sum { gap: 14px; padding: 14px; }
        .p-iera-fz__ico { width: 42px; height: 42px; border-radius: 12px; }
        .p-iera-fz__ttl { font-size: 16px; }
        .p-iera-fz__eyebrow { font-size: 10px; letter-spacing: .14em; }
        .p-iera-fz__state { padding: 0; border: 0; min-height: 0; }
        .p-iera-fz__state::before { content: none !important; }
      }
      @media (prefers-reduced-motion: reduce) { .p-iera-fz__sum, .p-iera-fz__state, .p-iera-fz__state::after { transition: none; } }
    </style>
    <div class="l-container l-container--wide">
      <div class="p-iera-fz__box">
        <details class="p-iera-fz__details">
          <summary class="p-iera-fz__sum">
            <span class="p-iera-fz__ico" aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v20M4 7l16 10M4 17 20 7M9.5 3.5 12 6l2.5-2.5M9.5 20.5 12 18l2.5 2.5"/></svg></span>
            <span class="p-iera-fz__txt">
              <span class="p-iera-fz__eyebrow">%(eyebrow)s</span>
              <h2 class="p-iera-fz__ttl" id="iera-fz-title">%(title)s</h2>
              <span class="p-iera-fz__sub">%(sub)s</span>
            </span>
            <span class="p-iera-fz__state" aria-hidden="true"></span>
          </summary>
%(widget)s
        </details>
      </div>
    </div>
    <script>
      (function () {
        var d = document.querySelector('.p-iera-fz__details');
        if (!d) return;
        // Mở sẵn khi có đường dẫn trực tiếp tới công cụ (…/iera.html#iera-freeze-calc)
        function openIfHash() { if (location.hash === '#iera-freeze-calc') d.open = true; }
        openIfHash();
        addEventListener('hashchange', openIfHash);
      })();
    </script>
  </section>
%(end)s"""


def embed(lang):
    page = ROOT / lang / "Iera" / "iera.html"
    widget = io.open(WIDGET, encoding="utf-8").read()
    widget = re.sub(r"^\s*<!--.*?-->\s*", "", widget, count=1, flags=re.S)  # bỏ chú thích hướng dẫn ở đầu file
    widget = widget.replace('<section id="iera-fz"', '<section id="iera-fz" data-lang="%s"' % lang, 1)
    block = WRAPPER % dict(TEXT[lang], start=START, end=END, widget=widget.strip())

    html = io.open(page, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in html else "\n"
    block = block.replace("\r\n", "\n").replace("\n", nl)
    if START in html and END in html:
        a, b = html.index(START), html.index(END) + len(END)
        html = html[:a] + block + html[b:]
        action = "Đã cập nhật"
    else:
        if ROI_END in html:
            j = html.index(ROI_END) + len(ROI_END)
        else:
            i = html.find('class="p-iera-showcase"')
            if i < 0:
                sys.exit("Không tìm thấy phần p-iera-showcase trong " + str(page))
            j = html.index("</section>", i) + len("</section>")
        html = html[:j] + nl * 3 + "  " + block + html[j:]
        action = "Đã chèn"
    io.open(page, "w", encoding="utf-8", newline="").write(html)
    print(f"{action} công cụ cấp đông vào {page}")


if __name__ == "__main__":
    for lang in sys.argv[1:] or ["vi", "en", "ja"]:
        embed(lang)
