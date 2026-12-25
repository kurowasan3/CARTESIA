# Phase 1-B0・1-B 実装メモ（記録の検査・経過措置の検査・移行の道具）

仕様：`quality-standards.md` 第2.4版（2026-12-25 に原案を確定版とした。第2.3版は `quality-standards-v2.3.md`）。実装日：2026-12-25。
人の作業（GitHub の設定の確認・移行の実行・基準点のタグ）は `phase1b-procedure.md`。

## 1. この変更でしたこと・していないこと

| 区分 | 内容 |
|---|---|
| した | 第2.4版の判定（版に `level`・`scope` の配列と段階ごとの必須の範囲・欄の構成による関門・経過措置の関門）、記録の検査の符号（4.5節の15個）、経過措置の検査（5.1.6節の20個）の3層、移行の道具、CI の全履歴とタグの取得、build の L0（①）、テスト |
| していない | **`content/`・`new/` のデータの移行**（下の2節）。GitHub の設定の確認（5.1.4.3）。commit・push・タグ |

### 移行をこのリポジトリのデータにまだ適用していない理由

13.3節の順序では、移行（手順4〜6）の前に、(1) Phase 0.5〜1-A の変更を commit し、(3) リポジトリの設定を確かめることになっている。
台帳の `base_commit` は「移行の元にしたコミット」で、CI はそのコミットのデータから移行の道具をもう一度実行して1バイト同じかを確かめる（5.1.5節）。
いまは Phase 0.5〜1-A と類題 150問の変更が commit されていないので、`base_commit` に書けるコミットが無い。また 5.1.4.3 は「設定が確かめられないとき、1-B は始めない」。
そこで移行の道具までを作り、**作業用の写し**（このリポジトリを写し、未コミットの変更を仮のコミットにしたもの）で実行して確かめた（4節）。

## 2. 作ったファイル・変えたファイル

| ファイル | 内容 |
|---|---|
| `docs/improvement/quality-standards.md` | 第2.4版（原案を確定版にした。冒頭の注記・13節の見出しだけを変えた） |
| `docs/improvement/quality-standards-v2.3.md` | 第2.3版の写し（SHA-1 は確定前の `quality-standards.md` と同じ） |
| `tools/quality.py` | 第2.4版：`REV_FIELDS['problem']` に `level`（D1）、`SCOPES`・`REQUIRED_SCOPE`・`SCOPE_INVALID`（D2）、`gate(..., composition, transition=)`（D3・5.1.7）、`COMPOSITION_UNKNOWN`（`NUMERIC_UNKNOWN` を改名）、`TRANSITIONAL`、`schema_validator`・`expert_reviewed`・`strip_quality` |
| `tools/transition.py` | 経過措置の検査の3層（①今の状態・②変更の前後・③基準点と全履歴）、違反の記録（条件1〜7・覆う範囲・期待される内容 E・`resolution` の R1〜R6）、`active_marks`・`summary` |
| `tools/migrate_1b.py` | 移行の道具（5節・5.1.2節）。同じ入力から1バイト同じ出力 |
| `tools/schema/quality.schema.json` | `scope` を語の配列に（D2・D4）、経過措置の印 `transition` |
| `tools/schema/quality-v2.schema.json` | `quality.transition` |
| `tools/schema/problem.schema.json` | `quality` は旧形式と新しい形の**どちらか1つ**（`oneOf`） |
| `tools/schema/atlas.schema.json` | 項目は `reviewed`（旧形式）か `status`＋`review`（新しい形）のどちらか |
| `tools/check_schema.py`・`tools/atlas.py` | ファイルをまたぐ `$ref` を解決する検査器（`quality.schema_validator`）を使う |
| `tools/build_app_data.py` | L0：経過措置の検査の①（違反があれば build が止まる）。問題の `ok`（検証済み）は記録から計算（旧記録 `verified` は使わない）。解法カードの品質の欄は配信しない |
| `tools/atlas.py` | 図鑑の配信用データから `status`・`review` を除き、表示用の `reviewed` は記録から計算 |
| `tools/import_xlsx.py` | 台帳があるとき（1-B の後）、取り込みを止める（10節。`--check` は使える） |
| `tools/xlsx_to_content.py` | 台帳があるとき、品質の欄を作り直さない（今の content/ の `quality` を引き継ぐ。新しい問題は新しい形、管理表の「検証」の列は `legacy` だけ）。`check_sync.py` の照合（別の場所への取り込み）のため |
| `tools/check_sync.py` | 照合のための取り込みでは経過措置の L0 を走らせない（比べるだけ） |
| `.github/workflows/ci.yml` | `fetch-depth: 0`・`fetch-tags: true`、`pull-requests: read`、経過措置の検査の段階（`--ci --base`） |
| `tests/quality_rules.test.py` | 第2.4版に合わせた（33：scope、34：欄の構成、35：経過措置の関門、36：記録の欄の規則）。36 項目・313 件 |
| `tests/quality_mutation.test.py` | 置き換え元を第2.4版のコードに合わせ、変異 V1〜V6 を足した。40通りを検出・1通りが同値 |
| `tests/fixtures/quality/r1_r5.json` | `scope` を配列に |
| `tests/transition.test.py` | 作業用の git リポジトリで 5.1.8節を確かめる。29 項目・約200 件。5.1.8節の 42 行すべてに対応がある（テスト26） |
| `tests/run.mjs` | 上のテストと `tools/transition.py`（①②）を段階として登録 |

## 3. 仕様の解釈（実装で決めたこと。第2.4.x の改訂で仕様に書き戻す候補）

| # | 事項 | 決めたこと | 理由 |
|---|---|---|---|
| I1 | `reason` が実際と合うか（`content_changed` なのに版が同じ、など） | 行を**足したコミット**の状態で確かめる（②と③の各コミットの親との差）。①（今の状態）では確かめない | 失効の後に内容を戻したり公開し直したりするのは正当で、そのたびに過去の行が「実際と合わない」になってしまうため |
| I2 | B7（印を同じコミットで外す）の違反 | `TRANSITION_EXPIRY_WITHOUT_REMOVAL` で報告する（`EXPIRY_INVALID` ではなく） | 5.1.6節の操作の表がこの符号を指定しているため |
| I3 | 違反の記録で修復のコミット F を E と比べるファイル | 書いた違反の組の**対象がファイル**のもの、または違反が**そのファイルの規則**（失効の記録への行の追加など）のもの | 「P → A → 不正 B → C → 修復」（5.1.8節）では違反の対象は問題の id だが、修復は失効の記録のファイルで行うため |
| I4 | 「V の親は正当でなければならない」の例外 | 同じ行に書いた別の違反の組の窓で覆われる親の違反は除く | 片方の追加元が不正な競合では「不正な追加元」と「V・MERGE_CONFLICT」の両方を1つの行に書く（5.1.4.4）ので、V の親（不正な追加元を含む枝）は必ず違反しているため |
| I5 | V がマージで、P に同じ id の違う行が2つ残る | `resolution` の `superseded` と、追加元がすべて不正な行を P から除く。それでも2つ残れば `TRANSITION_INCIDENT_INVALID` | 「決まった親を優先して一方の行を除く規則は設けない」（5.1.4.4）ため |
| I6 | E の中で、F の親に無い正当な行の並び | P の行と F の親の行の後ろに、窓の中のコミットで現れた順に置く | 仕様は「その行が最後に現れた窓の中のコミットでの並び」。テストの範囲では差が出ない |
| I7 | 台帳の初回作成のプルリクエストと、タグを付ける前の main への push | ②が初回作成として通り、③の誤りが `TRANSITION_ANCHOR_MISSING` だけなら、③を `initial`（合格）にする | タグは main に入った後に人が付ける（5.1.5節）ので、タグの無い間の CI が必ず失敗してしまうため。タグを付けたら CI をもう一度実行する |
| I8 | `TRANSITION_PRE_ANCHOR_BRANCH` の対象 | 基準点の子孫でない親を持つマージのコミット（5.1.4.4 の書き方のとおり）。基準点の子孫でないコミットそのものは T1〜T8 で検査しない | 5.1.4.2 |
| I9 | 台帳が読めない（形が違う）ときの①の符号 | `TRANSITION_LEDGER_INVALID` | 5.1.6節では②だけの符号だが、①で読めない台帳を黙って通さないため |
| I10 | 台帳の書き方 | `json.dumps(indent=1)`＋改行。違う書き方は読めない台帳として扱う | 基準点と1バイト同じかを比べる（T1）ので、書き方を1通りにする |
| I11 | 内容のファイルが読めないコミット | `TRANSITION_HISTORY_INCOMPLETE` | 検査できないことを合格にしない |
| I12 | R6 の承認の取得 | GitHub の API（`/commits/{sha}/pulls` と `/pulls/{n}/reviews`）。`GITHUB_TOKEN`・`GITHUB_REPOSITORY` が無い手元では取得できず、`resolution` のある行は失敗になる | 検査できないことを合格にしない（R6） |
| I13 | 配信用のデータの `reviewed`（図鑑・解法カード） | 記録から計算（専門家確認済みのときだけ true）。`status`・`review` は配信しない | アプリの表示を変えずに、旧記録を検証状態に使わない（5節）。移行の前後で `data/` は `dataVersion` だけが変わる |
| I14 | 1-B の後の取り込みの注意（`issues`） | `quality` に書かず、取り込みの注意として表示するだけ | 新しい形の `quality` は `issues` を持たない。本格的な扱いは 1-C |

## 4. 作業用の写しでの確かめ（移行の予行）

`/tmp/mig`（このリポジトリの写し。未コミットの変更を仮のコミットにした）で次を確かめた。このリポジトリのデータは変えていない。

- `python3 tools/migrate_1b.py --base HEAD --date 2026-12-25`：台帳 382問（published だけ。非表示 150問は入らない）、書くファイル 75個（問題 71・図鑑 1・台帳・空の失効の記録・空の違反の記録）
- `python3 tools/transition.py`：①0件・②0件（初回作成として、移行の道具の再実行と1バイト同じ）
- `python3 tools/build_app_data.py`：`data/` の違いは `dataVersion` の6か所だけ（問題・図鑑・解法カードの表示は同じ）
- `python3 tools/check_schema.py`：532問すべて新しい形でスキーマに合う
- `python3 tools/quality.py --report`：経過措置の印 382問、検証状態はすべて未検証、図鑑 12項目は draft
- `node tests/run.mjs`：全段階（下の5節）

## 5. 知っておくこと

- **図鑑の 12項目は移行で `draft` になる**（5節の表）。1-B の時点では build はまだ公開状態で絞らないので表示は変わらないが、1-D で公開の関門を組み込むと、専門家の確認の記録が無い項目は表示されなくなる
- 移行の後、1-C までは `import_xlsx.py` での取り込みが止まる（10節）。問題を足すのは 1-C の後になる
- `tests/transition.test.py` は一時ディレクトリに git リポジトリを何十個も作るので、2分ほどかかる
