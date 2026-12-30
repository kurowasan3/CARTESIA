# docs について

ここの設計書の多くは、受験数学アプリ Lemma（v0.26）のものです。CARTESIA は Lemma と同じエンジンで動くので、
データの形式（data-spec.md）・学習記録の保全（data-integrity.md）・解法カードの形式（techniques.md）・品質確認の道具（quality.md）・
Web サービス化の設計（architecture/）の**仕組み**は、CARTESIA にもそのまま当てはまります。例に出てくる問題・分野は受験数学のものです。

**Lemma の数字や状況を CARTESIA のものと読み違えないでください。** 次の文書は冒頭に「Lemma の文書」と注記しています（v0.3.1）：

| 文書 | CARTESIA との関係 |
|---|---|
| quality.md | 道具と考え方は共通。「全問が検証済み」などの状況は Lemma のもの（CARTESIA の問題はいまは未確認） |
| improvement-plan.md | Lemma の改善計画。CARTESIA の計画ではない |
| simulation.md | 推薦のテストは共通。例は受験数学 |
| techniques.md | データの形式は共通。CARTESIA のカードは `content/techniques.json`。結びつきはタグの自動でなく1問ずつの指定 |

CARTESIA 自身の監査・課題・設計・改善計画・品質基準は `improvement/`（audit.md・issues.md・architecture.md・roadmap.md・atlas-schema.md・quality-standards.md）。
CARTESIA で違う点は README.md の「CARTESIA だけのもの」「まだ無いもの」「アカウントと同期」も見てください。
