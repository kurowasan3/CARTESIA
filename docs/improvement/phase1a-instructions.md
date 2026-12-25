# CARTESIA Phase 1-A：品質スキーマと判定の仕組み（指示書）

対象リポジトリ：https://github.com/kurowasan3/CARTESIA（ブランチ `main`）
仕様：`docs/improvement/quality-standards.md`（第2.3版）。この指示書と仕様が食い違うときは、仕様を正とし、食い違いを報告する。
仕様に定義が無い挙動は、暗黙に決めずに実装メモと完了報告に「未決事項」として残す（仕様 12 節に既知の未決事項がある）。

## 目的

品質基準 第2.3版の規則を、**データを変えずに**、スキーマと判定の関数として実装し、作り物のデータ（フィクスチャー）で全規則と不変条件をテストする。

Phase 1-A では、既存の問題・図鑑・取り込み・build・アプリには組み込まない。組み込みは 1-B（移行）以降。

## Phase 0：作業開始前の確認

1. リポジトリ・ブランチ・HEAD・作業ツリーを確認する
2. Phase 0.5 / 0.5.1 の変更（`docs/improvement/`、`tools/check_sync.py`・`tools/readme_stats.py`、テスト4本など）が commit 済みかを確認する。**未コミットなら、上書き・削除せずに保持し、作業前に報告する**
3. `node tests/run.mjs` が全段階通ることを確認する（Phase 0.5.1 の時点で 41 段階）
4. 仕様の 1.4・2（2.2 を含む）・3・4（4.1〜4.4）・5・11・12 節を読む

## 変更してよいもの・いけないもの

してよい（新しく作る）：
- `tools/schema/quality.schema.json`（確認の記録・系列・旧記録の共通の定義）
- `tools/schema/problem-quality-v2.schema.json`・`tools/schema/atlas-review-v2.schema.json` など、新しい形の `quality`・`status`・`review` のスキーマ（ファイル名は判断してよい。既存のスキーマとは別のファイルにする）
- `tools/quality.py`（判定の関数と、読むだけの報告）
- `tests/quality_*.test.py` と `tests/fixtures/quality/`（作り物のデータ）
- `tests/run.mjs` への新しいテストの登録
- `docs/improvement/` への実装メモの追記

してはいけない：
- `content/`・`new/`・`data/` の変更（問題・図鑑・選択肢・頻出度を含む）
- 既存のスキーマ（`tools/schema/problem.schema.json`・`atlas.schema.json` など）の変更。今のデータは旧形式のままで、`tools/check_schema.py` が通り続けること
- `js/`（アプリ）・`tools/import_xlsx.py`・`tools/xlsx_to_content.py`・`tools/build_app_data.py`・`tools/make_xlsx.py` の変更
- 依存パッケージの追加（`jsonschema` は CI に既にある）
- commit・push・PR・merge

## 実装するもの

### 1. スキーマ

- 公開状態：`draft`・`published`・`hidden`・`withdrawn` だけ。**今の `problem.schema.json` の公開状態にある `submitted`・`rejected` は新しい形に入れない**（`rejected` は確認の結果の名前なので、公開状態と混ぜない。今のデータでは使われていない。1-B で扱いを決める）
- 確認の記録：`id`・`date`・`rev`・`scope`・`result`（`ok`・`needs_revision`・`rejected`・`inconclusive`）・`notes`・`follows`（任意）・`corrects`（任意）。AI の記録は `model`、専門家の記録は `reviewer` が必須
- 置き場所（仕様 3.3 節）：問題とシミュレーターは `quality.status`・`quality.ai`・`quality.expert`・`quality.legacy`、図鑑の項目と解法カードは項目の `status` と `review.ai`・`review.expert`・`review.legacy`
- 検証状態（「AI確認済み」など）や L0・L1 の結果を書く欄は**作らない**（データに保存しない）

### 2. 判定の関数（`tools/quality.py`）

**すべて入力を変更しない純粋な関数にする**（引数の辞書・リストを書き換えない、並べ替えない）。記録の原本（`ai[]`・`expert[]`）は判定に使う表示とは別に扱う（仕様 4.4 節）。

| 関数 | 内容 | 仕様 |
|---|---|---|
| `compute_rev(obj, kind)` | 内容の版。**対象ごとの許可リスト**の項目だけを正規化して SHA-1 の先頭 12 文字。`status`・`quality`・`review`・`legacy`・確認の記録・生成物（`problems` など）は入れない。無い項目と `null`、数値と文字列を区別。配列はすべて順序を保つ。JSON の書き出しの形式を固定 | 4.2 節 |
| `check_track(records)` | 系列の原本の検査：`id` の重複、`follows`・`corrects` の参照先が同じ系列にあるか、`corrects` の競合（同じ記録を2つ以上が直接訂正）、`corrects` の循環、専門家の記録の訂正は同じ `reviewer` か。さらに判定用の表示で `follows` の参照先・循環・日付の順序を検査し直す。問題の一覧を返す | 4.1・4.3 節 |
| `effective(records)` | 判定用の表示：訂正された記録を、元の `id` のまま最後の訂正の内容に置き換え、訂正の記録そのものは除いた**新しい一覧**を返す。原本は変えない | 4.4 節 |
| `findings(records, current_rev)` | 判定用の表示で、各指摘（`needs_revision`・`rejected`）を1件ずつ、解決済み・未解決に分ける。系列の分岐と `follows` の無い `ok` を正しく扱う | 4.1 節 |
| `verification(obj, kind, l1=None)` | 判定用の表示で検証状態を段階ごとに計算。L1 は `pass`・`fail`・`stale`・`not_run`・`not_applicable`（省略は `not_run`）。`legacy` は**読まない** | 3.2 節 |
| `gate(obj, kind, l0, l1, numeric)` | 公開の関門。`l0`（`pass`・`fail`）は**必須の引数**で、`None` などは不合格（`L0_MISSING`）。L1 の `not_run` を `not_applicable` として扱わない。戻り値は `{allowed, reasons, warnings}` で、仕様 2.2 節の理由の符号をすべて列挙する。条件は対象の種類ごとの表で引く | 2・2.2 節 |
| `append_only(prev, cur)` | 追記だけの検査。訂正を反映した表示ではなく**原本どうし**を比べる：前回の `id` がすべて残る・その内容が完全一致・違いは新しい `id` の追加だけ | 4.3 節 |

版の許可リストは仕様 4.2 節の表をそのまま使う。シミュレーターの定義の書式は未定（仕様 12 節）なので、1-A ではシミュレーターの版は「定義の辞書と、モデルのコードの版の文字列を引数で受け取り、許可リストも引数で受け取る」形にし、未決事項として報告する。実装メモに「SHA-1 は内容の版の識別にだけ使い、セキュリティの用途ではない」と書く。

### 3. 読むだけの報告

`python3 tools/quality.py --report`：今の `content/` を読み、対象ごとの件数・公開状態・旧記録（`checks`・`verified`・`reviewed`）の値の分布・新しい形の記録の件数（今は 0）を表示する。**何も書き込まない。** 今のデータは旧形式なので、旧形式は `legacy` として読む（旧の `true` も検証状態にしない）。

## テスト（作り物のデータで）

少なくとも次をそれぞれ別のテストとして書く。期待する結果はテストの中に明記する。

1. **仕様 4.1 節の例（R1〜R5、版 A→B→C、今の版は C）**。各記録について、次を個別に期待値として書く：

   | 記録 | 解決の状態（指摘のとき） | 今の版の有効な合格か | 警告・拒否の対象か |
   |---|---|---|---|
   | R1（A、`needs_revision`） | 解決済み（R4→R3→R1） | —（指摘） | いいえ |
   | R2（B、`ok`、follows R1） | — | いいえ（版 B は古い）。R1 を解決しない | いいえ |
   | R3（B、`needs_revision`、follows R1） | 解決済み（R4） | — | いいえ |
   | R4（C、`ok`、follows R3） | — | はい | いいえ |
   | R5（C、`rejected`、follows R1） | **未解決**（R5 をたどって着く `ok` が無い） | — | はい：問題なら警告（`OPEN_FINDING_…`）、図鑑なら拒否 |

2. 系列をまたいだ `follows`（専門家の `rejected` に AI の `ok`）を `check_track` が拒否し、解決もしない
3. `follows` の無い `ok` は、今の版の合格に数えるが、過去の指摘を解決しない
4. 同じ版について `ok` と `rejected` が並ぶとき、`rejected` は未解決
5. 修正前と同じ版の `ok` は指摘を解決しない
6. 内容を1文字変えると `rev` が変わり、前の版の L2・L3 の `ok` が有効でなくなる
7. 正規化：行末の空白・改行コード・キーの順序・Unicode の合成の違いでは `rev` が変わらない
8. **版の対象外の項目**（問題の `level`・`tags`・`atlas`・`provenance`・`quality`、図鑑の `status`・`review`・`problems`・`former` など）を変えても `rev` が変わらない
9. **配列の順序**：解説（`solutions`）や図（`images`）、図鑑の `aliases` の順序を入れ替えると `rev` が変わる。無い項目と `null`、`2` と `"2"` で `rev` が違う
10. `inconclusive` は合格にも解決にも数えない
11. **多段の訂正**：K2 が K1 を、K1 が X を訂正するとき、判定用の表示の X は K2 の内容になり、K1・K2 は表示に別の記録として現れない。原本は3件とも残る
12. **訂正の競合**：同じ記録を2件が直接訂正すると `check_track` が拒否する
13. **`corrects` と `follows` の循環**：`corrects` だけの循環、訂正後の表示で `follows` が循環する場合を、それぞれ拒否する
14. **訂正された `rejected`**：原本には `rejected` が残り、判定は訂正後の内容（例：`needs_revision`、または版の書き間違いの訂正）で行われる。`append_only` は原本で比べるので、訂正の追加は通る
15. `corrects` が別の系列を指す、専門家の記録を別の `reviewer` が訂正する、をそれぞれ拒否する
16. `append_only`：記録の削除・`result` の書き換え・`notes` の書き換え・`id` の付け替えをそれぞれ検出し、追加（訂正の記録の追加を含む）だけなら通す
17. `legacy` の `human: true`・`dual: true`・`sympy: true`・`verified: true`、図鑑・解法カードの `reviewed: true` があっても、検証状態はすべて「未検証」
18. 公開の関門：問題は L3 なしで通る（L0 `pass`、数値問題は L1 `pass`、定性問題は L2 の有効な `ok`）。図鑑・解法カード・シミュレーターは L3 なしで拒否（`L3_MISSING`）。未解決の指摘は、問題では警告、図鑑などでは拒否
19. **L0 不合格・省略**：L2・L3 がすべて合格していても、`l0='fail'` と `l0=None` で拒否し、理由に `L0_FAIL`・`L0_MISSING` が入る
20. **L1 の未実行と対象外**：数値問題で `not_run` は拒否（`L1_NOT_RUN`）、`not_applicable` は矛盾として拒否（`L1_INCONSISTENT`）。定性問題の `not_applicable` は通る
21. 理由の列挙：複数の条件を同時に満たさないデータで、すべての理由の符号が返る（最初の1つで止まらない）
22. **純粋性**：すべての関数について、呼び出しの前後で入力（深いコピーとの比較）が変わらない
23. スキーマ：公開状態に `submitted`・`rejected`・`ai_checked` などを入れると拒否。検証状態の欄（`verified` など）を新しい形に足すと拒否
24. 仕様 11 節の不変条件の表の各行に、それを破るデータを作って拒否されることを確かめるテストがある（上と重なってよい。対応表をテストのコメントか報告に書く）
25. `--report` を実行しても `content/` のどのファイルも変わらない（実行前後のハッシュを比べる）

すべて `tests/run.mjs` に登録し、既存の全段階とあわせて通ること。

## 完了の条件

1. 上のテストがすべて通る
2. 既存のテストが全段階通る（`node tests/run.mjs`。ブラウザの段階は `--e2e`）
3. `git diff` で、`content/`・`new/`・`data/`・`js/`・既存のスキーマ・取り込み・build・`make_xlsx.py` に変更が無い
4. `python3 tools/quality.py --report` が今のデータを読めて、新しい形の合格の記録が 0 件と表示する
5. 仕様との食い違い・仕様だけでは決められなかった点が、報告に列挙されている

## 実装の制約（まとめ）

- Phase 1-A では既存のデータ・取り込み・build・アプリに接続しない
- 既存のデータ形式・スキーマ・テストの意味を変えない
- 仕様で決まっていない挙動は暗黙に決めず、実装メモと完了報告に未決事項として残す
- 関数は入力を変えない純粋な判定の関数にする
- 作業ツリーの既存の変更を保持し、commit・push・PR・merge をしない

## 報告すること

1. 作ったファイルと、それぞれの役割
2. 各規則（仕様の節番号）と、実装した関数・テストの対応表
3. 不変条件（仕様 11 節）と、それを守るテストの対応表
4. テストの結果（新しいテスト・既存の全段階）
5. `--report` の出力
6. 仕様で曖昧だった点と、実装で選んだ解釈（1-B に進む前に仕様へ書き戻すもの）
7. 1-B（既存データの移行）に進むための前提条件

問題が見つかった場合は、無理に完了扱いにしない。
