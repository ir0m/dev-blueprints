// irom Blueprints: 16:9 プレゼンテーションスライドテンプレート
#set page(
  width: 254mm,
  height: 142.875mm,
  margin: (x: 18mm, y: 14mm),
  fill: rgb("#ffffff"),
)
#set text(
  font: "Noto Sans CJK JP",
  lang: "ja",
  size: 16pt,
  fill: rgb("#111111"),
)
#set par(leading: 0.8em)

#let accent = rgb("#111111")
#let muted = rgb("#595959")
#let border = rgb("#d4d4d4")

#let slide(title, body) = {
  pagebreak(weak: true)
  block(
    width: 100%,
    stroke: (bottom: 1.5pt + border),
    inset: (bottom: 6pt),
    text(size: 22pt, weight: "bold", fill: accent, title),
  )
  v(10pt)
  body
}

// --- 表紙 ---
#v(1fr)
#text(size: 32pt, weight: "bold", fill: accent)[発表タイトル]
#v(8pt)
#text(size: 16pt, fill: muted)[サブタイトル・対象テーマ]
#v(16pt)
#text(size: 13pt, fill: muted)[irom　／　#datetime.today().display()]
#v(1fr)

#slide("1. 背景と課題")[
  - 解決したい課題を 1 文で明示する
  - 現行の制約と目標を 3 点以内で整理する
]

#slide("2. 設計と結果")[
  - 採用したアプローチとトレードオフ
  - 検証結果と今後のアクション
]
