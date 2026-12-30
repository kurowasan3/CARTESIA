# CARTESIA（大学化学）

CARTESIA は、答えを見せるのではなく、自力で考えて解ける頭をつくる大学化学の演習アプリです（v0.3.1）。
大学物理の [SPINOZA（ぶつりば）](https://github.com/kurowasan3/SPINOZA)（v0.8）と同じエンジン（受験数学アプリ [Lemma](https://github.com/kurowasan3/lemma) v0.34 と共通）・同じ仕組み・同じデザインで動き、問題と画面の一部だけが化学用です。
iPhone・iPad のブラウザで動き、ホーム画面に追加するとアプリとして使えます（PWA）。

<!-- stats:begin -->
**収録**：16科目＋融合・71分野・382問（1分野あたり 5〜8問）。難易度別：基礎 75・標準 93・演習 72・院試 71・院試難関 71。図のある問題 65問・図鑑 65項目・解法カード 34枚。
（この段落は `python3 tools/readme_stats.py` が `content/` から書き出す。手で直さない）
<!-- stats:end -->

各分野に 基礎・標準・演習・院試・院試難関 が1問以上ある。

化学数学 → 基礎化学 → 化学熱力学 → 量子化学 → 分光学 → 対称性と群論 → 統計熱力学 → 反応速度論 → 電気化学 → 分析化学 →
無機化学 → 錯体化学 → 有機化学 → 高分子化学 → 生化学 → 固体・表面化学 → 融合問題

| 科目 | 分野 |
|---|---|
| 化学数学 | 微分積分と微分方程式・線形代数と行列・確率・統計と誤差 |
| 基礎化学 | 物質量と化学量論・気体の性質・溶液と束一的性質 |
| 化学熱力学 | 第1法則とエンタルピー・第2法則とエントロピー・ギブズエネルギーと化学ポテンシャル・相平衡と相図・溶液の熱力学・化学平衡 |
| 量子化学 | 量子力学の基礎と簡単な系・水素原子と原子軌道・多電子原子と周期性・分子軌道法と化学結合・ヒュッケル法と共役系・計算化学の方法 |
| 分光学 | 回転スペクトル・振動スペクトル・電子スペクトルと光物理過程・磁気共鳴 |
| 対称性と群論 | 分子の対称性と点群・指標表と既約表現・選択律と分子軌道の対称性 |
| 統計熱力学 | ボルツマン分布と分配関数・分子の分配関数・統計熱力学による平衡定数と熱力学量 |
| 反応速度論 | 速度式と積分速度式・複合反応と反応機構・温度依存性と遷移状態理論・触媒と酵素反応・溶液反応・光化学と速い反応 |
| 電気化学 | 電解質溶液とイオンの活量・電極電位とネルンスト式・電池と電気分解・電極反応速度論 |
| 分析化学 | 酸塩基平衡と滴定・錯形成・沈殿平衡・酸化還元滴定・機器分析と定量 |
| 無機化学 | 原子構造と元素の周期性・化学結合と分子構造・固体の構造と格子エネルギー・酸塩基と酸化還元の無機化学・典型元素の化学 |
| 錯体化学 | 錯体の構造と異性・結晶場・配位子場理論・錯体の電子スペクトルと磁性・錯体の反応・有機金属化学 |
| 有機化学 | 構造と結合・共鳴・立体化学・酸性度と塩基性度・求核置換と脱離・付加反応・芳香族化合物の反応・カルボニル化合物の反応・ペリ環状反応と転位・有機合成と逆合成・スペクトルによる構造決定 |
| 高分子化学 | 重合反応・分子量と分子量分布・高分子の物性 |
| 生化学 | 生体分子の構造・酵素と代謝・生体エネルギー論 |
| 固体・表面化学 | 結晶と回折・固体の電子構造と物性・表面と吸着 |
| 融合 | 分野横断 |

難易度：0=基礎（意欲的な高校生でも解ける）・1=標準・2=演習・3=院試・4=院試難関。
難易度とは別に **頻出度**（高・中・低）がある（`content/values.json`。v0.1 では物理化学・有機・無機・分析などの中心科目の基礎〜院試を「高」、周辺科目の院試以上を「低」とした暫定の判定）。演習ではまだ解いていない問題のうち頻出度の高いものを優先して出す。

## できること（Lemma・ぶつりばと同じ）

- **ホーム**：「今日の演習」が主役。難易度と問題数は「出題の設定」のシートで変える。分野は科目のタイル、問題セット・全分野ランダムは一覧から
- **今日の学習**：今日解いた数／目標、中断した演習の「前回の続き」、復習待ちを先に新しい問題で埋める「今日の演習を始める」、「類題を1問追加」
- **全分野ランダム／分野ごとに演習／復習**（忘れ方を問題ごとに推定）、**段階ヒント**、**自信度**
- **答えを入力して自動採点**（書き方が違っても同じなら正解）。**解答の形式**を 記述式・選択式（4択）・自己採点 から選べる
- **判定がおかしい？**、**計算トレーニング**、**グラフ電卓**（平面・空間。ベクトルの式も書ける）、**問題を解きながらグラフ**
- **タブ**：今日・**図鑑**・**ツール**・定着度・設定（v0.3。旧「グラフ」「計算」は「ツール」の中。`#graph`・`#drill` の URL は「ツール」へ転送）
- **定着度**（科目のレーダー図・分野の色分け）、**検索**（タグの別名もまとめて）、**問題セット**、**ブックマーク**
- **アカウントと同期**（メールのコード。Lemma・ぶつりばと共通のアカウント）、**記録の書き出し・読み込み・消去**、オフライン動作、ライト／ダーク

### CARTESIA だけのもの

- **計算トレーニング（化学）**：物質量と濃度・pH（強酸・弱酸・緩衝液）・気体・反応速度（半減期・アレニウス）・熱力学（ΔG・平衡定数・起電力）・分光（光子のエネルギー・波数・吸光度）・行列と固有値（永年行列式）。v0.3.1 で数学の種目（微分・積分）を外した（`js/tools.js` の `DRILL_HIDDEN`。`js/drill.js` は Lemma と共通のまま）
- **グラフの例（化学だけ。v0.3 で数学の例と複素数平面のモードを画面から外した。エンジンは Lemma と共通のまま）**：マクスウェル＝ボルツマン分布・1次／2次反応・逐次反応・アレニウスプロット・モース／レナード＝ジョーンズポテンシャル・ファンデルワールス等温線・ミカエリス＝メンテン・ヒルの式・滴定曲線・水素原子の動径分布・ショットキー熱容量・マーカスの放物線・ラングミュア等温式、3D ではポテンシャルエネルギー面・2p 軌道
- **図鑑（v0.3）**：法則・概念を前提と関連でつないだ地図。項目ごとに代表の式・成り立つ条件・導出（1段ずつ開く）・よくある誤解。図のある項目もある。物理化学・反応・分子・分光と分析・無機と固体・生化学と高分子の6部門（項目数は冒頭の「収録」。`content/atlas/`）。v0.3.3 で足した項目を含め、専門家の確認はまだ受けていない
- **「関連」パネル（v0.3）**：問題の解答後・図鑑の項目・シミュレーターの下に、同じ部品で「この問題の図鑑・前提・関連する項目・この内容の問題（要復習 → 未着手 → 解いた の順）・解法カード・計算・シミュレーター」を種類ごとに3件まで。iPhone の幅では折りたたみ、広い画面では右の列。つながりは共通 ID（`con.`・`law.`・`calc.`・`sim.` など）で、build が逆向きも計算する（`data/links.json`）
- **ツール（v0.3）**：計算トレーニング・自由グラフ・シミュレーター（いまはグラフの化学の例を `sim.` の ID で開く）・計算ワークベンチ（準備中）
- **用語の説明**：解説に出てくる化学の用語（化学ポテンシャル・定常状態近似・点群・結晶場 など）に短い説明を添える
- 答えの入力は物理版と同じ記法（添字 `k_1`・`K_a`、ギリシャ文字、`≈` の近似値、`[単位]`）。pH・pKa・電位など相対誤差が意味をもたない量は絶対誤差で採点する（入力用の答えに `≈8.72 ±0.03abs`。正答との差が 0.03 以内なら正解で、境界の 8.69・8.75 も正解。v0.3.1）。`log` は自然対数なので、pH など常用対数の値は数値で答える
- **化学式・反応式・構造式で答える**：`Fe2(SO4)3`・`SO4^2-` は元素の数と電荷で、`2H2 + O2 -> 2H2O` は物質と係数で、構造式は SMILES（`CC(=O)O`）で原子のつながりを比べて採点する（`js/chem.js`）。入力中に読み取った形（構造式なら分子式）を表示し、異性体や係数の定数倍のちがいは知らせる
- **問題の図**：構造式（RDKit で描く）・反応の流れ・実験装置・単位格子・滴定曲線・アレニウスプロット・相図・NMR／IR スペクトル・エネルギー図などを問題文や解説に入れる（`figs/*.svg`、`tools/figsrc.py`）。図には内容を文章で説明した代替テキストが付く（読み上げ用）
- **解法カード**：「状態量は計算しやすい経路でつなぐ」「pH は主役の化学種で場合分けする」など、考え方の型ごとに、手順・式の意味・使う場面・最初に見る情報・成り立つ条件・よくある誤りと、その解法を使う問題をまとめる（ホームの「解法から選ぶ」）
- マスコットはサンショウウオの **ケクレ**（ベンゼン環をウロボロスの夢から思いついたというケクレから）
- テーマ色は青緑、アイコンはベンゼン環

### まだ無いもの

- **解法カードはまだ一部の問題だけ**（枚数は冒頭の「収録」。主な解法のある問題は382問のうち198問）。内容は専門家の確認をまだ受けていない（カードにもそう表示する）。
  足すときは `content/techniques.json` にカードを書き、`new/*.json` の問題に `technique_main`・`technique_support` を付けて取り込む（`docs/techniques.md`）
- **図の付いた問題はまだ一部**（問題数は冒頭の「収録」）。図を足すときは `tools/PROBLEM_GUIDE.md` の「図」を参照

## 問題管理表から問題を取り込む

問題の元データ（原稿）は `new/*.json`（科目ごと、検査済み）。これを `CARTESIA問題管理表.xlsx` にまとめ、「正規データ `content/`」と「アプリ用データ `data/`」に変換します（形式は [docs/data-spec.md](docs/data-spec.md)）。
**正規データは `content/`** で、取り込みは `new/` → `content/` の一方向です。`new/` の各問題は `id`（問題 ID）を持ち、取り込んでも ID と作成日は変わりません。`content/` を直接直したときは同じ変更を `new/` にも入れ、`python3 tools/check_sync.py` で一致を確かめます（設計は `docs/improvement/data-sync.md`）。

```sh
pip3 install openpyxl jsonschema sympy antlr4-python3-runtime==4.11 rdkit   # rdkit は図を描く・構造式を検査するときだけ
python3 tools/validate_new.py new/TH.json /tmp/v-TH   # 新しい問題の検査（すべて OK になるまで直す）
python3 tools/make_xlsx.py                            # new/*.json → CARTESIA問題管理表.xlsx（既存の問題の ID は変わらない）
python3 tools/import_xlsx.py CARTESIA問題管理表.xlsx   # content/ と data/ を作り直す（選択式の選択肢も）
python3 tools/check_sync.py --write-ids               # 新しく取り込んだ問題の ID を new/ に書き戻す
python3 tools/check_sync.py                           # new/ と content/ が一致しているか（取り込みの往復で同じ content/ になるか）
python3 tools/readme_stats.py                         # この README の「収録」の数を content/ から書き直す
node tests/run.mjs                                    # 検査（全部 ✓ になればOK）
```

- 科目・分野は `tools/chem_fields.py`。分野ID（`TH-03` など）は `content/taxonomy.json` で固定。新しい分野は `EXTRA_FIELDS` に足し、`--new-fields` を付けて取り込む
- 問題ID（`TH-03-002` など）は変えない・消さない（`tests/golden/ids.txt` と照合）。出さない問題はタグに `非表示`
- 問題を増やしたら `python3 tools/audit_data.py --write-golden` で台帳を更新し、`content/values.json`（頻出度）も足す
- 問題の作り方は `tools/PROBLEM_GUIDE.md`
- 問題セット：`content/collections/` に JSON を置いて `python3 tools/build_app_data.py`（基礎ひとまわり・標準ミックス・院試の物理化学・院試の有機・無機）
- タグの言い換え：`content/tags.json` の `aliases`

## アカウントと同期（Supabase）

アカウントは Lemma と共通の Supabase プロジェクト「lemma」を使い、学習記録はアプリごとに別の表に保存します（Lemma は `lemma_state`、ぶつりばは `butsuriba_state`、CARTESIA は `cartesia_state`）。

1. Supabase の SQL Editor で `supabase/schema.sql` を1回実行（表 `cartesia_state` と RLS）
2. 続けて `supabase/guard.sql` を実行（サーバー側の検査。Lemma と同じ関数をこの表にもつなぐ）。
   Lemma 側で guard.sql の新しい版を適用済みなら、末尾のトリガーの行だけを実行する（`select lemma_private.guard_version();` で版を確認）
3. 接続先は `js/config.js`（Lemma と同じ Project URL と Publishable key）

- 同じメールアドレスなら Lemma・ぶつりばと同じアカウントになる。退会するとアカウントごと消えるので、ほかのアプリの記録も消える（画面とプライバシーポリシーに明記）
- 端末の記録は `cartesia.v1` に保存（ぶつりばの `lemma-physics.v1` とは別の名前。同じオリジン（github.io）でも混ざらない）

## 公開する

`main` に push すると GitHub Actions が検査（`node tests/run.mjs --e2e`）を行い、通ったら配信用の `dist/`（アプリ本体と `data/` だけ）を配置します（`.github/workflows/ci.yml`）。

- **GitHub Pages**（既定）：リポジトリの Settings → Pages → Source を「**GitHub Actions**」にする。`https://kurowasan3.github.io/CARTESIA/` で開ける。
  `content/`・`tools/`・`tests/` は配信されない
- **Cloudflare Pages**：Variables `CF_PAGES_PROJECT`、Secrets `CLOUDFLARE_API_TOKEN`・`CLOUDFLARE_ACCOUNT_ID` を登録すると、GitHub Pages の代わりにこちらに配置する
- 更新したら `sw.js` の `VERSION` を上げる（端末のキャッシュが入れ替わる）

全問題の「問題 → 解答」PDF（科目ごと、1ページに1問、しおり付き）は `node tools/make_pdf.cjs data pdf && python3 tools/merge_pdf.py pdf` で `pdf/` に作れます。

ローカルで試すときは `python3 -m http.server` を実行して `http://localhost:8000` を開きます。

## 構成

Lemma・ぶつりばと同じ（`js/`・`content/`・`data/`・`tools/`・`tests/`・`supabase/`・`docs/`）。CARTESIA で足した・変えたもの：

```
tools/chem_fields.py      科目・分野・難易度の一覧（取り込みの入口）
tools/make_xlsx.py        new/*.json → 問題管理表
tools/check_sync.py       new/ と content/ の一致の検査（--write-ids で新しい問題の ID を new/ に書き戻す）
tools/PROBLEM_GUIDE.md    問題の作り方（化学版）
new/                      問題の元データ（検査済み JSON、科目ごと）
content/values.json       頻出度の判定
content/collections/      問題セット
js/drill.js               計算トレーニング（化学）
js/ui.js                  サンショウウオのケクレ・声かけ・化学者のことば
js/app.js                 グラフの例・用語の説明・科目の略称
js/chem.js                化学式・反応式・構造式（SMILES）の読み取りと照合
js/atlas.js               図鑑の画面と「関連」パネル（data/atlas.json・data/links.json）
js/tools.js               「ツール」タブ（計算トレーニング・自由グラフ・シミュレーターの入口）
content/atlas/<部門>.json 図鑑のマスター（schema cartesia.atlas/1）
content/tools.json        計算・シミュレーターの台帳（calc.・sim. の ID と開き先）
tools/readme_stats.py     README の「収録」の数を content/ から書き出す（`--check` は検査で使う）
tools/atlas.py            図鑑の検査（Schema・参照先・前提の循環・ID の台帳 tests/golden/atlas.txt）と逆引き
tools/chem.py             同じものの Python 版（「答え」列との照合）
tools/chemfig.py          図を描く道具（構造式は RDKit）
tools/figsrc.py           問題の図の定義 → figs/*.svg
tools/mechsk.py           反応機構の図を描く道具（原子と電荷の数を確かめながら描く）
figs/                     問題の図（管理表の「図」列から名前で参照）
```

`docs/` の多くは Lemma の設計書で、CARTESIA のエンジンと共通です（例・問題数・検証の状況は受験数学のもの。CARTESIA の現状ではない。[docs/README.md](docs/README.md)）。CARTESIA の監査と改善計画は `docs/improvement/`。

## 設計の根拠

- 想起練習・分散学習：Dunlosky et al. (2013), *Psychological Science in the Public Interest*
- 交互練習：Rohrer et al. (2020), *Journal of Educational Psychology*
- 答えを出さないAI支援：Bastani et al. (2025), *PNAS*

大学化学（とくに院試レベル）での効果は未検証です。
