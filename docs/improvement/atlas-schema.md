# 図鑑のデータ書式（`cartesia.atlas/2` 案）

現行の `cartesia.atlas/1`（v0.3、12 項目）を、後方互換のまま広げる。`/1` のファイルはそのまま読める。`/2` で足す欄は、すべて省略可。

## 1. ファイルの構成

```
content/atlas/
  physchem.json     物理化学（法則・概念）
  inorganic.json    無機・錯体（元素・結晶・配位化合物）
  organic.json      有機（官能基・反応・機構・分子）
  analytical.json   分析・分光
  materials.json    高分子・固体・表面
  bio.json          生化学
```

ファイルの先頭：

```json
{ "schema": "cartesia.atlas/2", "section": "organic", "name": "有機化学", "order": 5, "desc": "…", "items": [ … ] }
```

## 2. 項目の共通の欄

| 欄 | 必須 | 型 | 内容 |
|---|---|---|---|
| `id` | ○ | 文字列 | 共通 ID（`architecture.md` 3 節）。公開後は変えない |
| `kind` | ○ | 列挙 | `concept`・`law`・`molecule`・`reaction`・`mechanism`・`spectrum`・`crystal`・`pointgroup`・`polymer`・`biomolecule` |
| `name` | ○ | 文字列 | 表示名 |
| `aliases` | | 文字列の配列 | 検索と自動の候補づけに使う別名 |
| `field` | ○ | 分野 ID | 主な分野（`TH-02` など）。複数の分野に関わる場合も 1 つ |
| `fields` | | 分野 ID の配列 | 副の分野 |
| `level` | | 0〜4 | 学ぶ段階の目安（問題の難易度と同じ尺度） |
| `summary` | ○ | 文字列 | 2 文以内の要約 |
| `tex` | | 文字列 | 中心の式 |
| `body` | | 文字列（TeX 混在） | 説明の本文。300〜800 字を目安 |
| `conditions` | ○（law） | 配列 | 成り立つ条件。`{text, breaks?}`。`breaks` は「破れるとどうなるか」 |
| `derivation` | | 配列 | 導出の段。`{tex, why}` |
| `facts` | | オブジェクト | 種類ごとの事実の欄（3 節） |
| `misconceptions` | ○ | 配列 | よくある誤り。`{wrong, right, problems?}`（その誤りを突く問題の ID） |
| `links` | | オブジェクト | `requires`・`uses`・`related`・`contrasts`・`example`・`generalizes` の各配列（図鑑 ID） |
| `calc` | | 配列 | 計算の道具の ID |
| `sim` | | 配列 | シミュレーターの ID |
| `cards` | | `"auto"` または配列 | 解法カードの ID |
| `problems` | | オブジェクト | 承認済みの問題の結びつき（5 節） |
| `figure` | | `{id, caption}` | 図（`figs/<id>.svg`。問題の図と共用。v0.3.3 で実装。代替テキストは SVG の `<title>`） |
| `sources` | ○ | 配列 | 出典。`{title, edition?, chapter?, pages?, url?}`。`/1` の文字列も可 |
| `status` | ○ | 列挙 | 公開状態（6 節）。`/1` の項目は移行で `draft` |
| `review` | ○ | オブジェクト | 確認の記録（6 節）。`/1` の `reviewed` は `review.legacy` に移し、検証状態には使わない |
| `former` | | 配列 | 旧 ID |

## 3. 種類ごとの `facts`

| kind | `facts` の欄（例） |
|---|---|
| `law` | `variables`（記号・意味・単位）、`limits`（極限での形） |
| `molecule` | `formula`（化学式）、`smiles`、`mw`（g/mol、計算で検査）、`pointgroup`（図鑑 ID）、`props`（融点・pKa など、出典つき） |
| `reaction` | `equation`（反応式。build で原子と電荷の保存を検査）、`conditions`（試薬・溶媒・温度）、`mechanism`（`mech.` の ID）、`stereo`（立体の結果） |
| `mechanism` | `steps`（巻き矢印の段。`{tex, figure?}`）、`rate_law`、`intermediates`、`evidence`（速度論・立体・同位体の証拠） |
| `spectrum` | `technique`（IR・NMR・UV・MS など）、`ranges`（特性の値の範囲と単位）、`selection_rules` |
| `crystal` | `lattice`、`coordination`、`z`（単位格子中の式量数）、`example` |
| `pointgroup` | `order`、`operations`、`character_table`（表の ID）、`examples`（分子の ID） |
| `polymer` | `monomer`（分子の ID）、`polymerization`（反応の ID）、`tg`・`tm` |
| `biomolecule` | `class`、`pathway`、`key_enzymes` |

数値の事実には単位と出典を必ず付ける：`{"value": 4.76, "unit": "", "source": 0}`（`source` は `sources` の添字）。

## 4. 検査（`tools/atlas.py check` に足す）

1. ID の形式・重複・`former` との衝突
2. `links`・`calc`・`sim`・`cards`・`problems` の参照先が実在する
3. `requires` に循環が無い（前提の依存グラフは非巡回）
4. `facts.formula`・`facts.equation` が `tools/chem.py` で読め、反応式は原子と電荷が保存する
5. `facts.mw` が化学式からの計算と 0.01 以内で一致
6. `facts.smiles` が `formula` と同じ組成（作問の環境では RDKit、無ければ簡易照合）
7. `kind: law` は `conditions` が 1 つ以上、すべての項目が `misconceptions` を 1 つ以上
8. `status` が `published` の項目は `sources` に章かページがある
9. 黄金テスト（`tests/golden/atlas.txt`）：ID と名前と参照の一覧が変わったら差分で知らせる

## 5. 問題との結びつき

問題側の `atlas` 欄（v0.3 で導入済み）を正とし、図鑑側の `problems` は build が逆引きで作る。

```json
"atlas": [
  {"id": "law.henderson-hasselbalch", "role": "uses"},
  {"id": "con.buffer", "role": "tests"}
]
```

- `role`：`uses`（解くのに使う）・`tests`（理解を問う）・`example`（具体例として出てくる）。`/1` の文字列の配列は `uses` として読む
- **自動の結びつきは候補に下げる**。`tools/atlas.py candidates` が、タグ・別名・本文の一致から候補を CSV（問題 ID・図鑑 ID・根拠・既定の判定）に出す。人が `ok`／`no` を付けた CSV を取り込むと、`ok` だけが問題の `atlas` 欄に入る（管理表の「図鑑」列）
- 画面では、明示の結びつきを「この概念の問題」、承認前の候補を出さない
- **v0.3.3 の実装**：自動の結びつきを公開データから外した。候補は `python3 tools/atlas.py --candidates` が標準出力に出す（CSV の取り込みは未実装）。`role` も未実装で、`atlas` は ID の配列のまま

## 6. 公開状態と確認の記録

置き場所は `quality-standards.md` 第2.1版 3.3節で全対象とそろえる。

| 欄 | 内容 |
|---|---|
| `status`（項目の直下） | 公開状態だけ：`draft`・`published`・`hidden`・`withdrawn`。人が決める。`published` は公開の関門（今の版に対する専門家の有効な `ok` があり、未解決の `needs_revision`・`rejected` が無い）を通らないと build が拒否する |
| `review.ai[]`・`review.expert[]` | 確認の記録。書式は問題の `quality.ai`・`quality.expert` と同じ（`quality-standards.md` 4節）。追記だけ |
| `review.legacy` | `/1` の `reviewed` などの旧記録。検証状態には使わない |

```json
"status": "draft",
"review": {
  "ai": [{"id": "ai-1", "date": "2026-12-21", "rev": "…", "model": "…", "scope": "式・条件・数値", "result": "ok", "notes": "…"}],
  "expert": [{"id": "ex-1", "date": "…", "rev": "…", "reviewer": "（記名または匿名 ID）", "scope": "全体", "result": "needs_revision", "notes": "…"}],
  "legacy": {"reviewed": false}
}
```

- 「AI確認済み」「専門家確認済み」などの検証状態はデータに書かない。build が記録から計算する
- AI の記録と専門家の記録は別の系列で、系列をまたいで修正要求を解決しない（`quality-standards.md` 4.1節）
- 解法カード（`content/techniques.json`）も同じ書式にする

## 7. 例（反応）

```json
{
  "id": "rx.diels-alder",
  "kind": "reaction",
  "name": "ディールス＝アルダー反応",
  "aliases": ["Diels–Alder", "[4+2] 付加環化"],
  "field": "OR-08",
  "level": 2,
  "summary": "共役ジエンとジエノフィルが一段階で六員環を作る [4+2] 付加環化。立体特異的で、エンド則に従うことが多い。",
  "facts": {
    "equation": "C4H6 + C2H4 -> C6H10",
    "mechanism": "mech.pericyclic-concerted",
    "stereo": "ジエノフィルの cis/trans はそのまま保たれる（スプラ・スプラ）"
  },
  "conditions": [{"text": "ジエンが s-cis 配座をとれる", "breaks": "s-trans に固定されたジエンは反応しない"}],
  "misconceptions": [{"wrong": "エンド体は熱力学的に安定だから生成する", "right": "エンド体は速度論的生成物（二次軌道相互作用）。熱力学的にはエキソ体が安定なことが多い", "problems": ["OR-08-002"]}],
  "links": {"requires": ["con.frontier-orbitals"], "related": ["rx.retro-diels-alder"]},
  "cards": ["tech.woodward-hoffmann-count"],
  "sources": [{"title": "Clayden Organic Chemistry", "edition": "2nd", "chapter": "34"}],
  "review": {"status": "draft"}
}
```

（例の問題 ID・カード ID は書式を示すためのもの。実際の結びつきは承認作業で決める。）
