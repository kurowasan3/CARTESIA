# Phase 1-B の人の作業の手順（GitHub の設定・移行・基準点のタグ）

第2.4版 13.3節の順序のうち、この作業環境からはできない手順（GitHub の設定を読む・push・タグ）を、上から順に行う。
仕様：`quality-standards.md` 5.1.4.3・5.1.5・5.1.4.1。実装：`phase1b-notes.md`。

## 0. 前提

- 1-B0 の実装（`tools/transition.py`・`tools/migrate_1b.py`・CI の変更・テスト）が手元にある
- 手元で `node tests/run.mjs` がすべて通る

## 1. Phase 0.5〜1-B0 の変更を commit して main に入れる（13.3節 手順1・2）

データの移行は**まだ含めない**（移行のコミットは問題の内容の変更を混ぜてはならない。5.1.5節 条件2）。

```
git switch -c phase1b0
git add -A
git commit -m "Phase 0.5〜1-B0：品質基準 第2.4版・記録の検査・経過措置の検査・移行の道具・類題150問（非表示）"
git push -u origin phase1b0
```

プルリクエストを作り、CI が通ったら main にマージする。この時点の CI の③は `not_started`（移行の前）で合格になる。

## 2. リポジトリの設定を確かめて記録する（13.3節 手順3。5.1.4.3）

**確かめられなければ、ここで止まる（1-B を始めない）。**

| 設定 | 場所 | 内容 |
|---|---|---|
| main の保護 | Settings → Rules → Rulesets（または Branches） | CI（`ci / test`）の合格を必須・force push の禁止・削除の禁止・**管理者にも適用**（推奨） |
| プルリクエストの承認 | 同じ ruleset | main へのマージに承認を1件以上必須（違反の記録の `resolution` の R6 のため） |
| タグの保護 | Settings → Rules → Rulesets → New tag ruleset | 対象 `transition-anchor*`。作成・更新・削除を制限し、移行の担当者だけが1回作れるようにする。作った後は更新・削除を誰にも許さない |
| CI の権限 | `.github/workflows/ci.yml` の `permissions` | `pull-requests: read`（この変更で入れた） |
| Actions の権限 | Settings → Actions → General → Workflow permissions | 既定の `GITHUB_TOKEN` で上の `permissions` が使えること |

API で確かめる例（`gh` が使えるとき）：

```
gh api repos/kurowasan3/CARTESIA/rulesets
gh api repos/kurowasan3/CARTESIA/branches/main/protection
```

記録は `docs/improvement/phase1b-settings.md` に書いて commit する（確かめた日・方法・確かめた人・各設定の値）。

## 3. 移行を実行する（13.3節 手順4〜7）

main の最新から枝を作る。**比べる元のコミット（`base_commit`）は、この枝を作った時点の main の先端**になる。

```
git switch main && git pull
git switch -c phase1b-migration
python3 tools/migrate_1b.py --base HEAD --date $(date +%F)
python3 tools/build_app_data.py
python3 tools/transition.py          # ①0件・②0件（初回作成）・③ not_started
node tests/run.mjs
git add content data
git commit -m "Phase 1-B：既存データの移行（品質の欄だけ。382問に経過措置の印・台帳）"
git push -u origin phase1b-migration
```

- 道具が「旧公開状態 submitted・rejected がある」で止まったら、その問題の公開状態を人が決めてから、手順1からやり直す（D7）
- このコミットには移行の道具の出力（`content/`）と、作り直した `data/` 以外を入れない
- プルリクエストを作る。CI の②は、比べる元（プルリクエストの元のコミット）から移行の道具をもう一度実行して1バイト同じかを確かめる。③は「初回作成」（`initial`）として合格になる
- **プルリクエストの作成からマージまでに main を進めない**（main が進むと比べる元が変わり、`base_commit` と合わなくなる。そのときは手順3をやり直す）

## 4. main に入れて、基準点のタグを付ける（13.3節 手順8。5.1.4.1）

マージした後（squash でも通常のマージでもよい）、**main の上で台帳を初めて含むコミット**に、注釈つきのタグを1回だけ付ける。

```
git switch main && git pull
C=$(git log --format=%H --diff-filter=A -- content/quality/transition-ledger.json | tail -1)
git show --stat $C | head            # 移行のコミットであることを確かめる
git tag -a transition-anchor -m "Phase 1-B 移行の基準点" $C    # 署名できるなら -s
git push origin transition-anchor
```

タグを push したら、main の CI をもう一度実行し（Actions → ci → Re-run all jobs）、③が `pass` になることを確かめる。以後、③が毎回動く。

## 5. 1-C まで管理表から取り込まない（13.3節 手順9）

`python3 tools/import_xlsx.py` は台帳があると止まる。`--check`（別の場所で比べるだけ）は使える。

## 6. 移行の後に経過措置の問題を直すとき（5.1.7節）

同じコミットで次の3つを行う：内容を直す・印 `quality.transition` を外す・失効の記録に1行を足す。

```
{"id": "AN-01-001", "expired_at": "2027-01-10", "reason": "content_changed", "expired_version": "<台帳の rev>", "based_on_commit": "<作業を始めたときの main の先端>"}
```

- 行は `content/quality/transition-expired.json` の末尾に、上の書き方（キーの順・`", "` と `": "`）で1行にする
- `based_on_commit` は**main の上のコミット**にする（作業用の枝だけのコミットを書いて squash すると失敗する）
- 直した版で L1・L2 を通すか、公開状態を `draft` にする（印を外すと通常の関門になる。1-D から）

## 7. CI の③が失敗したとき（5.1.4.4）

1. CI の出力から、違反したコミット・符号・対象を確かめる
2. main から枝を作り、違反を直すコミット F を作る（直前の正当な状態に戻し、その後の正当な追記は残す）
3. 同じ枝に、違反の記録 `content/quality/transition-incidents.json` に1行を足す**別の**コミットを作る（`fixed_by_commit` は F）
4. プルリクエストを作り、**squash せずに**（通常のマージで）取り込む
