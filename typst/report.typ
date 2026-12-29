// irom Blueprints: 日本語レポート標準テンプレート
#set document(title: "レポートタイトル", author: "irom")
#set page(
  paper: "a4",
  margin: (top: 24mm, bottom: 24mm, left: 22mm, right: 22mm),
  numbering: "1 / 1",
)
#set text(
  font: "Noto Serif CJK JP",
  lang: "ja",
  size: 10.5pt,
  fill: rgb("#14243c"),
)
#set par(leading: 0.85em, justify: true)
#set heading(numbering: "1.1")

#let accent = rgb("#1d3f72")
#let surface = rgb("#f6f8fb")
#let border = rgb("#dbe2ed")

#show heading.where(level: 1): it => {
  v(14pt)
  block(
    below: 8pt,
    stroke: (bottom: 1pt + border),
    inset: (bottom: 4pt),
    width: 100%,
    text(size: 14pt, weight: "bold", fill: accent, it),
  )
}

#let callout(title, body) = block(
  width: 100%,
  fill: surface,
  stroke: (left: 3pt + accent, rest: 0.5pt + border),
  radius: 4pt,
  inset: 12pt,
  [
    #text(weight: "bold", fill: accent, title)
    #v(4pt)
    #body
  ],
)

// --- タイトル ---
#align(left)[
  #text(size: 19pt, weight: "bold", fill: accent)[レポートタイトル]
  #v(6pt)
  #text(size: 10pt, fill: rgb("#58677c"))[作成日: #datetime.today().display()　／　作成者: irom]
]
#v(12pt)

= 目的と背景

ここに目的と背景を書く。

#callout("要点")[
  重要な前提条件や結論を簡潔にまとめる。
]

= 手法・考察

数式の例：$E = m c^2$、または別行数式：

$ integral_0^infinity e^(-a x^2) dif x = 1/2 sqrt(pi / a) quad (a > 0) $

= まとめ

得られた結果と次の課題をまとめる。
