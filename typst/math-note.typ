// irom Blueprints: 数理・物理ノートテンプレート（院試・研究準備向け）
#set document(title: "数理・物理ノート", author: "irom")
#set page(
  paper: "a4",
  margin: (top: 20mm, bottom: 20mm, left: 20mm, right: 20mm),
  numbering: "1",
)
#set text(
  font: "Noto Serif CJK JP",
  lang: "ja",
  size: 10pt,
  fill: rgb("#111111"),
)
#set par(leading: 0.8em, justify: true)
#set math.equation(numbering: "(1)")
#set heading(numbering: "1.1")

#let accent = rgb("#111111")
#let surface = rgb("#f5f5f5")
#let border = rgb("#d4d4d4")
#let bra(x) = $lr(chevron.l #x |)$
#let ket(x) = $lr(| #x chevron.r)$

#let theorem(kind, title, body) = block(
  width: 100%,
  fill: surface,
  stroke: (left: 2.5pt + accent, rest: 0.5pt + border),
  radius: 4pt,
  inset: 10pt,
  breakable: true,
  [
    #text(weight: "bold", fill: accent)[#kind：#title]
    #v(4pt)
    #body
  ],
)

#text(size: 18pt, weight: "bold", fill: accent)[数理・物理ノート]
#v(4pt)
#text(size: 9.5pt, fill: rgb("#595959"))[更新日: #datetime.today().display()]
#v(10pt)

= 定義・定理の確認

#theorem("定理", "エルミート演算子の固有値")[
  ヒルベルト空間上のエルミート演算子 $hat(A) = hat(A)^dagger$ の固有値はすべて実数であり、異なる固有値に属する固有状態は互いに直交する。
]

= 導出と計算例

$ hat(H) ket(psi_n) = E_n ket(psi_n) $ <eq:schrodinger>

式 @eq:schrodinger から状態の時間発展を導く。

= 演習・メモ

- 成立条件や極限での振る舞いを確認する。
