# 訂正した82問の確認用一覧（2026-12-30）

全532問の AI による点検（第3・5〜11回）で直した82問を、人が確かめるための一覧。**重要な順**に A〜E へ分け、それぞれ公開中の問題を先に並べた。

これは確認の順番を示すもので、確認の結果ではない。82問とも、人の確認はまだ済んでいない。

| 区分 | 内容 | 問題数 | うち公開中 |
|---|---|---|---|
| [A](#a) | 問題文の誤り・答えの大きな誤り | 13 | 9 |
| [B](#b) | 答えの値の小さな修正 | 10 | 7 |
| [C](#c) | 化学の説明の誤り | 18 | 11 |
| [D](#d) | 説明を正確にしたもの | 21 | 14 |
| [E](#e) | 途中の値と文の直し | 20 | 14 |
| 計 | | 82 | 55 |

時間が限られるときは、**A の13問と C の18問**、それに D のうち「資料と一部」の4問（OR-01-003・OR-04-004・OR-05-005・SP-01-005）を先に見る。B は電卓で確かめられる。

## 見方

- **問題番号**を押すと、直す前と後の文を並べた [corrections-review-diff.md](corrections-review-diff.md) の、その問題へ移る
- **根拠**：直すときに何で確かめたか
  - 計算：与えられた値や定義から計算して確かめた
  - 検索：ウェブ検索で出た資料の内容と合わせた（原典は読んでいない）
  - 資料と一致・資料と一部：はじめは AI の知識だけで直し、2026-12-30 にウェブの資料と照らした33問。一致 29問、一部だけ確かめられた 4問、食い違い 0問。押すと[照合の結果](#sources)へ移る
  - 文：言葉づかいだけの直し
- **確認**の欄に、よければ「OK」、直すなら理由を書く。区分・番号は確認しやすくするためのもので、アプリには使わない
- 【非】は非表示の問題（アプリには出ていない）

この欄に書いても、アプリやデータの「人の確認」にはならない。正式に記録するには、[docs/quality.md](../quality.md) の6節の手順（`quality.csv` の【人】の9項目に記入）を使う。

<a id="a"></a>

## A　問題文の誤り・答えの大きな誤り（13問）

直す前は、正しく解いても不正解になる、条件が足りない、読み方で答えが変わる、間違った知識を覚える、のどれかだった問題。**ここだけは全部見てほしい。**

| 番号 | 問題 | どう変えたか | 確かめること | 根拠 | 確認 |
|---|---|---|---|---|---|
| 1 | [TH-06-003](corrections-review-diff.md#th-06-003)<br>ファントホッフの式／平衡定数の温度変化 | 答え 320 K → **325 K**。計算違いで、正しい答えが不正解になっていた | ln(1/0.148) = (57200/8.314)(1/298 − 1/T) を解いて 325 K になるか | 計算 |  |
| 2 | [OR-04-003](corrections-review-diff.md#or-04-003)<br>置換と脱離の競合 | 速度定数を k_S = 3.0、k_E = 1.0 から **1.0 と 4.0**（×10⁻³）に変え、答え 0.75 → **0.20**。2-ブロモプロパンとエトキシドで置換が主、という設定が実際と逆だった | 実際も脱離が約8割でよいか。解説の「置換は2粒子→2粒子、脱離は2粒子→3粒子」は正しいか | 検索 |  |
| 3 | [GC-03-005](corrections-review-diff.md#gc-03-005)<br>浸透圧のビリアル展開／モル質量と第2ビリアル係数 | 第2ビリアル係数の単位 mol L g⁻² → **mol cm³ g⁻²**。数値 7.3×10⁻⁴ は同じ。前の単位では1000倍ずれる | Pa L²/g² を RT で割ると mol m³/kg² = mol cm³/g² になるか | 計算 |  |
| 4 | [IN-05-005](corrections-review-diff.md#in-05-005)<br>ハーバー＝ボッシュ法の平衡組成 | K = 1.45×10⁻⁵ の温度 723 K → **773 K** | アンモニア合成（N₂ + 3H₂ ⇌ 2NH₃、1 bar 基準）の表で、773 K の K が 1.4〜1.6×10⁻⁵ くらいか | 計算 |  |
| 5 | [SF-01-003](corrections-review-diff.md#sf-01-003)<br>消滅則と格子の判定 | ピーク3本の比 2:4:6 → **単純立方か体心立方のどちらか、7本の比 1:2:…:7**。3本では格子を決められなかった | 単純立方では 7 が欠けるか。問い方は自然か | 計算 |  |
| 6 | [GT-02-003](corrections-review-diff.md#gt-02-003)<br>水の全変位の分解と基準振動 | 「前問と同じ指標表」→ **C₂ᵥ の指標表と分子の置き方を問題文に書いた** | 指標表と、x・y・z・回転の既約表現の割り当ては正しいか | 計算 |  |
| 7 | [PO-01-004](corrections-review-diff.md#po-01-004)<br>共重合組成式（メイヨー＝ルイスの式） | 「r₁r₂ が 0 に近いとき」に **「r₁, r₂ がどちらも1より小さく」** を足した | 足した条件で、答えが交互共重合に決まるか | [資料と一致](#s-po-01-004) |  |
| 8 | [OR-04-005](corrections-review-diff.md#or-04-005)<br>E2 のアンチペリプラナー要請／メンチルとネオメンチル | 塩化メンチルの説明を「隣の2つの C 上の置換基」から **「Cl・イソプロピル基・メチル基がすべてエクアトリアル」** に変えた | 塩化ネオメンチルを「Cl だけがアキシアル」と書いてよいか | [資料と一致](#s-or-04-005) |  |
| 9 | [SP-04-005](corrections-review-diff.md#sp-04-005)<br>動的 NMR／合体温度から回転障壁 | DMF → **「ある N,N-ジメチルアミド」**。合体温度 330 K は DMF には低すぎる | DMF の回転障壁は約 88 kJ/mol でよいか | 検索 |  |
| 10 | [CO-02-006](corrections-review-diff.md#co-02-006)【非】<br>四面体型錯体が高スピンになりやすい理由 | Co²⁺・d⁷ → **Fe²⁺・d⁶**。四面体型の d⁷ には高スピンと低スピンの区別がない | 四面体型の d⁶ は高スピン e³t₂³（不対4）、低スピン e⁴t₂²（不対2）でよいか | [資料と一致](#s-co-02-006) |  |
| 11 | [BC-03-006](corrections-review-diff.md#bc-03-006)【非】<br>静止膜電位／ゴールドマンの式と陰イオン・陽イオンの平衡電位 | 膜電位の定義を **「外側を基準にした内側の電位」** に直した（前は文が矛盾していた） | 式の濃度比の向きと、答えの符号が合っているか | [資料と一致](#s-bc-03-006) |  |
| 12 | [GC-02-007](corrections-review-diff.md#gc-02-007)【非】<br>グレアムの法則／ウランの濃縮に必要な段数 | 段数の計算に **丸める前の倍率を使う** と書き足した。1.0043 を使うと339段になり、答えの338段とずれる | 338段になるか。問い方は自然か | 計算 |  |
| 13 | [MA-03-008](corrections-review-diff.md#ma-03-008)【非】<br>正規分布と管理図／外れて見える点の期待数 | 「続けて同じ側」→ **「2回とも上側」**。前の文では答えが2倍になる読み方もできた | 0.02275² = 5.2×10⁻⁴ でよいか | 計算 |  |

<a id="b"></a>

## B　答えの値の小さな修正（10問）

丸めや途中の計算の違い。PO-03-004 は表示だけ、KI-03-007 は採点の基準だけを直した。どれも前の答えを入れても正解のまま。電卓で確かめられる。

| 番号 | 問題 | どう変えたか | 確かめること | 根拠 | 確認 |
|---|---|---|---|---|---|
| 14 | [IN-03-004](corrections-review-diff.md#in-03-004)<br>ボルン＝ランデの式 | 5.2 倍 → **5.3 倍** | 4 × (281.4/210) × (6/7)/(7/8) = 5.25 | 計算 |  |
| 15 | [SP-02-005](corrections-review-diff.md#sp-02-005)<br>ラマン散乱／ストークス線と反ストークス線の強度比 | 0.133 → **0.132** | 0.10889 × (19256/18338)⁴ = 0.1324 | 計算 |  |
| 16 | [QC-04-003](corrections-review-diff.md#qc-04-003)<br>異核2原子分子の極性／HF のイオン性 | 0.415 → **0.416** | 1.83 × 3.336×10⁻³⁰ ÷ (1.602×10⁻¹⁹ × 9.17×10⁻¹¹) = 0.4156 | 計算 |  |
| 17 | [GC-01-003](corrections-review-diff.md#gc-01-003)<br>加熱減量と混合物の組成／炭酸水素ナトリウムと炭酸ナトリウム | 0.0160 → **0.0159** mol | 1.160/105.99 + 0.00500 = 0.01594 | 計算 |  |
| 18 | [ST-02-003](corrections-review-diff.md#st-02-003)<br>熱的ド・ブロイ波長と並進の分配関数／N₂ | 1.43 → **1.44** ×10²⁹ | 1.00×10⁻³ ÷ (1.910×10⁻¹¹)³ = 1.435×10²⁹ | 計算 |  |
| 19 | [AN-04-005](corrections-review-diff.md#an-04-005)<br>高分解能質量分析と同位体パターン | 21.4 % → **21.6 %**（近似でなく正確な比にした） | 20 × 0.0107/0.9893 = 0.2163。近似の 21.4 を答えにするほうがよいか | 計算 |  |
| 20 | [PO-03-004](corrections-review-diff.md#po-03-004)<br>WLF 式と時間–温度換算 | 表示 1.16 s → **1.2 s**（有効数字2桁の設問）。採点は 1.16 ± 5 % のまま | 86400 × 1.34×10⁻⁵ = 1.16 | 計算 |  |
| 21 | [QC-01-010](corrections-review-diff.md#qc-01-010)【非】<br>トンネル効果／電子・陽子・重陽子の透過確率 | 8.5 → **8.7** ×10⁻²⁰ | e^(−43.89) = 8.7×10⁻²⁰ | 計算 |  |
| 22 | [IN-02-006](corrections-review-diff.md#in-02-006)【非】<br>イオン結合の形成／電子移動が有利になる距離 | −442 → **−441** kJ/mol | −588.7 + 147.2 = −441.5（丸めない値では −441.48） | 計算 |  |
| 23 | [KI-03-007](corrections-review-diff.md#ki-03-007)【非】<br>ベル＝エバンス＝ポラニーの関係／反応熱から活性化エネルギーを見積もる | 採点の基準 2.27 → **2.25** ×10⁴（表示の答えは同じ） | 計算し直すと 2.25×10⁴ になるか | 計算 |  |

<a id="c"></a>

## C　化学の説明の誤り（18問）

答えは変わらないが、解説か方針に誤った知識が書かれていた。**専門家か教科書での確認がいちばん役に立つ。** 知識だけで直したものは、下の「資料との照合」に結果がある。

| 番号 | 問題 | どう変えたか | 確かめること | 根拠 | 確認 |
|---|---|---|---|---|---|
| 24 | [OR-08-004](corrections-review-diff.md#or-08-004)<br>ピナコール転位とバイヤー＝ビリガー酸化 | ε-カプロラクトンは「ナイロン6の原料」→ **ポリカプロラクトンの原料**。ナイロン6は ε-カプロラクタム | 左のとおりでよいか | [資料と一致](#s-or-08-004) |  |
| 25 | [CO-01-006](corrections-review-diff.md#co-01-006)<br>錯体の化学式と幾何異性 | 化学式の配位子の順を「陰イオン性が先」→ **電荷によらず記号のアルファベット順** | IUPAC 2005年勧告の規則と合うか | 検索 |  |
| 26 | [OR-06-002](corrections-review-diff.md#or-06-002)<br>部分速度因子 | オルトは「2位置あってもパラより不利」→ **1位置あたりではパラより低いが、量はオルト体が多い** | オルト体 58 %・パラ体 37 % と合うか | 計算 |  |
| 27 | [IN-05-004](corrections-review-diff.md#in-05-004)<br>貴ガス化合物／XeF₂ の結合エネルギー | 「F–F より強い結合ができるので発熱」→ **1本を切って2本できるので発熱** | Xe–F 133、F–F 158 kJ/mol でよいか | 計算 |  |
| 28 | [IN-04-003](corrections-review-diff.md#in-04-003)<br>フロスト図／マンガンの酸化状態の安定性 | NE° の説明を「−ΔG°/F に比例」→ **単体からできるときの ΔG° を F で割ったもの** | フロスト図で低いほど安定、と向きが合うか | [資料と一致](#s-in-04-003) |  |
| 29 | [KI-05-005](corrections-review-diff.md#ki-05-005)<br>マーカス理論と逆転領域 | 逆転領域の交点は「生成物の放物線の反対側」→ **反応物の放物線の谷の反対側**。「発熱的」→「発エルゴン的」 | 放物線2本を描いて交点の位置を確かめる | [資料と一致](#s-ki-05-005) |  |
| 30 | [QC-01-005](corrections-review-diff.md#qc-01-005)<br>環の上の粒子／ベンゼンの自由電子環モデル | 204 nm を「強い吸収帯」としていた → **184・204・256 nm の3つに分かれ、特に強いのは 184 nm** | 3つの帯の波長と強さ | 検索 |  |
| 31 | [QC-03-005](corrections-review-diff.md#qc-03-005)<br>ヘリウム原子の摂動論と変分法 | ヘリウムの変分法に残る誤差 1.5 eV → **軌道の形 約0.4 eV と電子相関 約1.1 eV に分けた** | ハートリー＝フォック極限 −2.8617 E_h から計算した値と合うか | 計算 |  |
| 32 | [QC-06-002](corrections-review-diff.md#qc-06-002)<br>クープマンスの定理と計算コスト | クープマンスの定理の値が大きめになる理由に、**軌道緩和のほうが電子相関より大きい** ことを足した | 「ふつう緩和のほうが大きい」と言ってよいか | [資料と一致](#s-qc-06-002) |  |
| 33 | [QC-06-005](corrections-review-diff.md#qc-06-005)<br>密度汎関数のスケーリングとビリアル定理 | λ に比例するのは「交換相関」→ **交換だけ**。相関は比例しない | 交換と相関のスケーリングの性質 | 検索・[資料と一致](#s-qc-06-005) |  |
| 34 | [SP-03-005](corrections-review-diff.md#sp-03-005)<br>蛍光共鳴エネルギー移動（FRET）による距離測定 | FRET の距離の誤差「最大3割」→ **κ² が 4 なら3割ほど短く、0 に近いと長く見積もる** | (4 ÷ 2/3)^(1/6) = 1.35。長短の向きは合うか | 計算 |  |
| 35 | [KI-01-009](corrections-review-diff.md#ki-01-009)【非】<br>$t_{3/4}/t_{1/2}$ の比で反応次数を見分ける | 1.5次の例「H₂＋Br₂ の臭素の次数」→ **アセトアルデヒドの熱分解** | 1.5次として教科書にあるか | [資料と一致](#s-ki-01-009) |  |
| 36 | [AN-01-010](corrections-review-diff.md#an-01-010)【非】<br>金属イオンの加水分解と水溶液の酸性 | 鉄(III) の色を薄くする酸を「塩酸」→ **硝酸**（塩酸ではクロリド錯体の黄色が残る） | 左のとおりでよいか | [資料と一致](#s-an-01-010) |  |
| 37 | [AN-02-007](corrections-review-diff.md#an-02-007)【非】<br>弱酸の塩の溶解度の pH 依存（CaF₂） | フッ化物で歯が溶けにくくなる理由を「HF の pKa が低い」→ **OH⁻ がずっと弱い塩基の F⁻ に置き換わる**。溶解度積も小さいことを足した | この説明で十分か | [資料と一致](#s-an-02-007) |  |
| 38 | [BC-01-014](corrections-review-diff.md#bc-01-014)【非】<br>トリプシン消化で生じるペプチドの数 | トリプシン断片の C 末端は「必ず K か R」→ **もとの C 末端を含む断片を除く** | 左のとおりでよいか | 計算 |  |
| 39 | [BC-03-007](corrections-review-diff.md#bc-03-007)【非】<br>ATP 合成酵素の c リングと P/O 比 | P/O 比 2.5 は「2.31 を丸めた値」→ **ATP 1個に H⁺ 4個とした 10/4** | 2.5 の由来の説明として正しいか | [資料と一致](#s-bc-03-007) |  |
| 40 | [OR-10-009](corrections-review-diff.md#or-10-009)【非】<br>質量スペクトル／マクラファティ転位で異性体を見分ける | マクラファティ転位で切れる結合を「β–γ」→ **α–β** | 左のとおりでよいか | [資料と一致](#s-or-10-009) |  |
| 41 | [X-01-009](corrections-review-diff.md#x-01-009)【非】<br>大気中のメタンの寿命と定常濃度 | 見積もり 0.87 ppm と実際の約1.9 ppm の差を「放出が約2倍」→ **室温の速度定数を使い、寿命を短く見積もったため** | 実際の寿命は約10年でよいか | [資料と一致](#s-x-01-009) |  |

<a id="d"></a>

## D　説明を正確にしたもの（21問）

間違いとまでは言えない、または影響が小さい記述。気になる分野だけ見てもよい。

| 番号 | 問題 | どう変えたか | 確かめること | 根拠 | 確認 |
|---|---|---|---|---|---|
| 42 | [IN-01-005](corrections-review-diff.md#in-01-005)<br>相対論効果と金の性質 | 金の 6s の収縮の理由を「内殻の s に直交するため」→ 6s 電子自身が核の近くで高速になるため | 相対論効果の説明としてよいか | [資料と一致](#s-in-01-005) |  |
| 43 | [IN-02-002](corrections-review-diff.md#in-02-002)<br>形式電荷と共鳴／硝酸イオン | 硝酸イオンの N–O 122 pm → 約 125 pm | 結合距離の表の値 | 検索 |  |
| 44 | [IN-02-005](corrections-review-diff.md#in-02-005)<br>3中心結合の分子軌道／XeF₂ とジボラン | XeF₂ の F の電荷 −1/2 を、軌道の係数から数える説明にした | F の σ 電子 1 + 1/2 = 3/2 個 | 計算 |  |
| 45 | [CO-02-003](corrections-review-diff.md#co-02-003)<br>吸収スペクトルから Δo／チタン(III) 錯体 | 500 nm の吸収を「緑〜黄緑」→「青緑〜緑」 | 色の呼び方 | [資料と一致](#s-co-02-003) |  |
| 46 | [KI-04-005](corrections-review-diff.md#ki-04-005)<br>不均一触媒のラングミュア＝ヒンシェルウッド機構 | 設問と解説から、要らない条件 K_B p_B ≪ 1 を外した | 条件なしで θ_A = 1/2 になるか | 計算 |  |
| 47 | [KI-05-001](corrections-review-diff.md#ki-05-001)<br>光化学の量子収率と光子のエネルギー | 量子収率が「1 を超えれば」→「1 を大きく超えれば」連鎖 | 表現はよいか | [資料と一致](#s-ki-05-001) |  |
| 48 | [OR-01-003](corrections-review-diff.md#or-01-003)<br>共鳴と電荷の非局在化 | アミドの回転障壁 約70 → 約60〜90 kJ/mol | 値の幅 | [資料と一部](#s-or-01-003) |  |
| 49 | [OR-04-004](corrections-review-diff.md#or-04-004)<br>加溶媒分解とグルンワルド＝ウィンスタイン式 | m = 1 の意味を「ほぼ完全に電荷が分離」→「tert-ブチルクロリドと同じくらい大きく分離」 | グルンワルド＝ウィンスタイン式の m の意味 | [資料と一部](#s-or-04-004) |  |
| 50 | [OR-05-005](corrections-review-diff.md#or-05-005)<br>カルボカチオンの転位と生成物比 | 17 %・83 % を仮定の値と書いた | この比を載せた教科書があるか | [資料と一部](#s-or-05-005) |  |
| 51 | [OR-06-006](corrections-review-diff.md#or-06-006)<br>フリーデル＝クラフツアシル化と還元 | 「アシリウムイオンがベンゼンを攻撃」→「ベンゼンの π 電子がアシリウムイオンを攻撃」 | 矢印の向き | [資料と一致](#s-or-06-006) |  |
| 52 | [OR-07-003](corrections-review-diff.md#or-07-003)<br>ケト–エノール互変異性 | K = 4.0 を「非極性溶媒中」→「ある有機溶媒中」 | 表現はよいか | [資料と一致](#s-or-07-003) |  |
| 53 | [OR-07-008](corrections-review-diff.md#or-07-008)<br>フィッシャーエステル化と平衡 | 少量の硫酸は触媒で、平衡定数は変えないと書いた | 多量のときの説明もよいか | [資料と一致](#s-or-07-008) |  |
| 54 | [PO-02-005](corrections-review-diff.md#po-02-005)<br>高分子鎖の広がり／自由回転鎖と特性比 | ペンタン効果を「ゴーシュの連続の禁止」→ 向きの違うゴーシュ g⁺g⁻ の連続が避けられる | 左のとおりでよいか | [資料と一致](#s-po-02-005) |  |
| 55 | [SP-01-005](corrections-review-diff.md#sp-01-005)<br>核スピン統計／オルト水素とパラ水素 | CO₂ の線の間隔 4B を、純回転でなく振動回転スペクトルの話にした。途中の値 0.923 → 0.925 も直した | CO₂ は純回転の吸収を示さない、でよいか | 計算・[資料と一部](#s-sp-01-005) |  |
| 56 | [OR-09-007](corrections-review-diff.md#or-09-007)【非】<br>炭素が1つ減る転位／ホフマン転位とクルチウス転位の生成物の分子式 | ホフマン・クルチウス転位は遊離のアシルニトレンを通らない、とした。クルチウス転位は熱の場合とし、光では通る道もあると足した | 「通らないと考えられている」でよいか | [資料と一致](#s-or-09-007) |  |
| 57 | [OR-10-011](corrections-review-diff.md#or-10-011)【非】<br>窒素則と不飽和度／分子イオンの質量から | 窒素則の説明に「N を含まない化合物では」を足した | 例外の書き方はよいか | [資料と一致](#s-or-10-011) |  |
| 58 | [TH-03-006](corrections-review-diff.md#th-03-006)【非】<br>液体を満たした密閉容器を温めたときの圧力の上昇 | 水の α と κ_T の温度 25 ℃ → 20 ℃ | 20 ℃ の水で α = 2.1×10⁻⁴ K⁻¹ か | [資料と一致](#s-th-03-006) |  |
| 59 | [QC-01-007](corrections-review-diff.md#qc-01-007)【非】<br>箱の中の粒子／部分区間の存在確率と古典極限 | 箱の中の粒子の節と山の説明を直した | n = 3 と偶数の n のグラフと合うか | 計算 |  |
| 60 | [QC-01-009](corrections-review-diff.md#qc-01-009)【非】<br>ド・ブロイ波長／電子線と中性子線で結晶を見る | 「室温より冷たい熱中性子」→「室温程度の熱中性子」（波長 約0.15 nm） | 波長の値 | [資料と一致](#s-qc-01-009) |  |
| 61 | [SP-01-006](corrections-review-diff.md#sp-01-006)【非】<br>回転ラマンスペクトル／双極子をもたない N₂ と核スピン統計 | 回転ラマンの ΔJ = ±2 の理由の文を直した | 1回転で分極率は2回もとに戻る、でよいか | [資料と一致](#s-sp-01-006) |  |
| 62 | [SP-03-010](corrections-review-diff.md#sp-03-010)【非】<br>レーザーパルスの光子の数と1分子あたりの励起 | 可逆な吸収の減少を「光退色」→「基底状態のブリーチ」 | 用語はよいか | [資料と一致](#s-sp-03-010) |  |

<a id="e"></a>

## E　途中の値と文の直し（20問）

答えも化学の内容も変わらない。時間があれば。

| 番号 | 問題 | どう変えたか | 確かめること | 根拠 | 確認 |
|---|---|---|---|---|---|
| 63 | [SF-03-005](corrections-review-diff.md#sf-03-005)<br>昇温脱離法（TPD）／レッドヘッドの式 | 途中の対数 31.32 → 33.62（前は式どおりに計算すると答えと合わなかった） | ln(4×10¹⁴) = 33.62 | 計算 |  |
| 64 | [AN-01-002](corrections-review-diff.md#an-01-002)<br>弱酸と緩衝液／酢酸 | 途中の式を pKa = 4.745 に。答え 4.66 と合うようにした | 4.745 − 0.087 = 4.66 | 計算 |  |
| 65 | [SF-02-004](corrections-review-diff.md#sf-02-004)<br>自由電子モデルのフェルミエネルギー | 途中の値 8.53 → 8.51 ×10¹⁹ | (3π² × 2.65×10²⁸)^(2/3) | 計算 |  |
| 66 | [ST-01-004](corrections-review-diff.md#st-01-004)<br>サッカー＝テトロードの式／アルゴンの標準エントロピー | 途中の値 1.007 → 1.006 ×10⁷ | ln = 16.12 | 計算 |  |
| 67 | [ST-02-004](corrections-review-diff.md#st-02-004)<br>電子の分配関数／NO の低い励起状態 | 途中の値 1.116 → 1.115 | 2 e^(−121/207.1) | 計算 |  |
| 68 | [KI-01-004](corrections-review-diff.md#ki-01-004)<br>異なる初濃度の2次反応 A+B | 書きかけの文（「… ではなく」）を消した | 読んで意味が通るか | 文 |  |
| 69 | [KI-03-002](corrections-review-diff.md#ki-03-002)<br>2点から活性化エネルギーと頻度因子 | 「次問で」を消した | 同上 | 文 |  |
| 70 | [KI-03-003](corrections-review-diff.md#ki-03-003)<br>アイリングの式／活性化エンタルピーと活性化エントロピー | 「前問の反応」→「ある1次反応」 | この問題だけで解けるか | 文 |  |
| 71 | [KI-04-003](corrections-review-diff.md#ki-04-003)<br>競合阻害 | 「前問の酵素」→「ある酵素」 | この問題だけで解けるか | 文 |  |
| 72 | [IN-05-002](corrections-review-diff.md#in-05-002)<br>ウェイドの規則／ボランの骨格電子対 | ウェイドの規則の意味の通らない文を直した | もとの多面体は八面体（6頂点） | [資料と一致](#s-in-05-002) |  |
| 73 | [QC-02-001](corrections-review-diff.md#qc-02-001)<br>ボーアのエネルギー準位／水素の線スペクトル | スペクトル系列の方針の文を直した | 読んで意味が通るか | 文 |  |
| 74 | [ST-03-004](corrections-review-diff.md#st-03-004)<br>アインシュタイン模型による固体の熱容量 | アインシュタイン模型の方針の文を直した | 同上 | 文 |  |
| 75 | [GT-03-003](corrections-review-diff.md#gt-03-003)<br>直積と遷移の偏光 | 「分子面に垂直」に、分子を xz 面内に置いたときという条件を足した | 同上 | 文 |  |
| 76 | [MA-02-002](corrections-review-diff.md#ma-02-002)<br>3×3 の行列式と固有値／アリル系 | アリル基を「一直線につながった」→「枝分かれせずに並ぶ」 | 同上 | 文 |  |
| 77 | [QC-01-006](corrections-review-diff.md#qc-01-006)【非】<br>光電効果／2つの波長からプランク定数と仕事関数 | 途中の値 4.960 → 4.956 eV | 4.956 − 2.659 = 2.30 | 計算 |  |
| 78 | [QC-02-007](corrections-review-diff.md#qc-02-007)【非】<br>水素原子／1s 電子が半径 r の球内にある確率 | 途中の値 P(2.6)・P(2.7) → 0.8912・0.9052 | 1 − e^(−2r)(1 + 2r + 2r²) | 計算 |  |
| 79 | [BC-01-013](corrections-review-diff.md#bc-01-013)【非】<br>尿素による化学変性と線形外挿法 | 途中の値 7.52 → 7.51 | e^(5.0/2.48) | 計算 |  |
| 80 | [AN-01-007](corrections-review-diff.md#an-01-007)【非】<br>緩衝能／pH の変わりにくさの定量 | 題名の日本語を直した | 読んで意味が通るか | 文 |  |
| 81 | [AN-04-022](corrections-review-diff.md#an-04-022)【非】<br>分離度の基本式／分離係数と保持係数のどちらを改善するか | 方針の日本語を直した | 同上 | 文 |  |
| 82 | [EC-01-006](corrections-review-diff.md#ec-01-006)【非】<br>伝導度滴定／当量点の前後の傾き | 「グロッタス機構」→「グロットゥス機構」 | 表記はよいか | 文 |  |

<a id="sources"></a>

## 資料との照合（33問、2026-12-30）

AI の知識だけで直した33問を、ウェブの資料と照らした結果。**一致 29問、一部 4問、食い違い 0問。** 照合のあと、OR-01-003・AN-02-007・OR-09-007 の解説だけを直した。問題文と答えは変えていない。

- 一致：訂正した内容の要点が資料と合った
- 一部：要点の一部は確かめたが、残りは書いた資料が見つからなかった
- 読んだところ：「本文」は資料のページの該当箇所を読んだもの。「検索の要約」は検索で出た要約だけで、資料の本文は読めていない
- 資料の多くは Wikipedia や大学の公開教材で、専門書や論文の原典ではない。**照合も AI によるもので、人の確認の代わりにはならない**

| 問題 | 結果 | 資料から分かったこと | 読んだところ | 資料 |
|---|---|---|---|---|
| <a id="s-or-01-003"></a>OR-01-003 | **一部** | DMF は 88 kJ/mol（検索の要約）で上の端と合う。ただし N,N-ジアルキルイソニコチンアミドは 61〜68、別のアミドは 16.4 kcal/mol（約69 kJ/mol）で、訂正したときの下の端 70 より低い例があったので、照合のあと「約60〜90」に広げた。ペプチド結合そのものの値は見つからなかった | 本文（DMF の値は検索の要約） | [UCL の NMR 資料](https://www.ucl.ac.uk/nmr/sites/nmr/files/L9_3_97_web.pdf)<br>[イソニコチンアミドの論文の要旨（AGRIS）](https://agris.fao.org/search/en/providers/122535/records/65df3d04b766d82b1800b5c8)<br>[Molecules 28, 8004 (2023)](https://www.mdpi.com/1420-3049/28/24/8004) |
| <a id="s-or-04-004"></a>OR-04-004 | **一部** | m はイオン化力への感度で、塩化 tert-ブチルを基準の反応とする（その m が 1）。「遷移状態で同じくらい電荷が分離している」と直接書いた資料は見つからなかった | 本文 | [Wikipedia: Grunwald–Winstein equation](https://en.wikipedia.org/wiki/Grunwald%E2%80%93Winstein_equation) |
| <a id="s-or-05-005"></a>OR-05-005 | **一部** | 17 %・83 % の比は見つからなかった。OpenStax は「同じ量の混合物」、LibreTexts は転位体が「やや多い」としている。仮定の値と断ったのは正しい。**比を実際に近い値に変えるかは、人が決める** | 本文（LibreTexts は検索の要約） | [OpenStax: Organic Chemistry 7.11](https://openstax.org/books/organic-chemistry/pages/7-11-evidence-for-the-mechanism-of-electrophilic-additions-carbocation-rearrangements)<br>[LibreTexts: Rearrangement of Carbocations](https://chem.libretexts.org/Bookshelves/Organic_Chemistry/Supplemental_Modules_%28Organic_Chemistry%29/Alkenes/Reactivity_of_Alkenes/Addition_Reactions_of_Alkenes/Rearrangement_of_Carbocations) |
| <a id="s-sp-01-005"></a>SP-01-005 | **一部** | 1本おきに線が欠けることと、極性のない直線分子が純回転（マイクロ波）の吸収を示さないことは確かめた。「4B」と書いた資料は見つからず、2B の間隔から1本おきに欠けるので 4B、と数えた | 本文と計算（1932年の論文は検索の要約） | [Phys. Rev. 41, 291 (1932)](https://doi.org/10.1103/PhysRev.41.291)<br>[arXiv: 2512.13889](https://arxiv.org/pdf/2512.13889)<br>[Wikipedia: Rotational spectroscopy](https://en.wikipedia.org/wiki/Rotational_spectroscopy) |
| <a id="s-po-01-004"></a>PO-01-004 | 一致 | 両方の値が 0 に近いと、どちらの単量体も相手とだけつながり、交互共重合になる。例は無水マレイン酸（0.01）とスチレン（0.02） | 本文 | [Wikipedia: Mayo–Lewis equation](https://en.wikipedia.org/wiki/Mayo%E2%80%93Lewis_equation) |
| <a id="s-or-04-005"></a>OR-04-005 | 一致 | 塩化ネオメンチルはメチル基とイソプロピル基がエクアトリアルで Cl がアキシアル、塩化メンチルは3つともエクアトリアル | 本文 | [OpenStax: Organic Chemistry 11.9](https://openstax.org/books/organic-chemistry/pages/11-9-the-e2-reaction-and-cyclohexane-conformation) |
| <a id="s-co-02-006"></a>CO-02-006 | 一致 | 四面体型の錯体は「ほとんどいつも」高スピン。低スピンの例外（ノルボルニル錯体など）が少しある。電子配置は数えて確かめた | 本文 | [Wikipedia: Spin states](https://en.wikipedia.org/wiki/Spin_states_%28d_electrons%29) |
| <a id="s-bc-03-006"></a>BC-03-006 | 一致 | 膜電位は V（内側）− V（外側）と定義する | 本文 | [Wikipedia: Membrane potential](https://en.wikipedia.org/wiki/Membrane_potential) |
| <a id="s-or-08-004"></a>OR-08-004 | 一致 | カプロラクトンの開環重合でポリカプロラクトン、カプロラクタムのほとんどがナイロン6になる。**補足**：カプロラクトンとアンモニアからカプロラクタムを作る道もあり、前の記述もまったくの誤りではない | 本文 | [Wikipedia: Caprolactone](https://en.wikipedia.org/wiki/Caprolactone)<br>[Wikipedia: Caprolactam](https://en.wikipedia.org/wiki/Caprolactam) |
| <a id="s-in-04-003"></a>IN-04-003 | 一致 | フロスト図の縦軸は ΔG°/F（= nE°）で、単体を 0 とし、低いほど安定。**補足**：還元の ΔG° で書く資料では符号が逆（−ΔG°/F）になる。訂正文は「単体からできるとき」なので合っている | 本文 | [LibreTexts: Latimer and Frost Diagrams](https://chem.libretexts.org/Bookshelves/Inorganic_Chemistry/Introduction_to_Inorganic_Chemistry_%28Wikibook%29/04%3A_Redox_Stability_and_Redox_Reactions/4.04%3A_Latimer_and_Frost_Diagrams)<br>[Wikipedia: Frost diagram](https://en.wikipedia.org/wiki/Frost_diagram) |
| <a id="s-ki-05-005"></a>KI-05-005 | 一致 | 発エルゴン性が λ を超えると障壁が再び上がる。交点の位置は書かれていないが、載っている放物線の式 y = x² と y = (x − d)² + c（λ = d²、c = ΔG°）から計算すると、−ΔG° > λ で x < 0、つまり生成物と反対の側になる | 本文と計算 | [Wikipedia: Marcus theory](https://en.wikipedia.org/wiki/Marcus_theory) |
| <a id="s-qc-06-002"></a>QC-06-002 | 一致 | 定理は「ふつう」イオン化エネルギーを大きめに出し、緩和のほうが相関より「少し大きい」。**補足**：相関が効いて順番が変わる N₂ のような例外がある。訂正文も「ふつう」としている | 本文 | [arXiv: cond-mat/0301344](https://arxiv.org/pdf/cond-mat/0301344)<br>[Wikipedia: Koopmans' theorem](https://en.wikipedia.org/wiki/Koopmans%27_theorem) |
| <a id="s-qc-06-005"></a>QC-06-005 | 一致 | 交換は E_x[n_γ] = γE_x[n]。相関は γ > 1 で E_c[n_γ] > γE_c[n] という不等式になり、比例しない | 本文 | [arXiv: 2207.03855](https://arxiv.org/pdf/2207.03855) |
| <a id="s-ki-01-009"></a>KI-01-009 | 一致 | アセトアルデヒドの熱分解の次数は実験で 3/2。ライス＝ヘルツフェルト機構（連鎖反応）で説明される | 本文 | [Wikipedia: Reaction mechanism](https://en.wikipedia.org/wiki/Reaction_mechanism) |
| <a id="s-an-01-010"></a>AN-01-010 | 一致 | 硝酸鉄(III) に硝酸を加えると加水分解が戻り、アクア錯イオンの色が見える。硝酸塩の水溶液はほぼ無色、塩化物の水溶液は黄色 | 本文 | [LibreTexts: Acidity of the Hexaaqua Ions](https://chem.libretexts.org/Bookshelves/Inorganic_Chemistry/Supplemental_Modules_and_Websites_%28Inorganic_Chemistry%29/Coordination_Chemistry/Complex_Ion_Chemistry/Acidity_of_the_Hexaaqua_Ions)<br>[Wikipedia: Iron(III) chloride](https://en.wikipedia.org/wiki/Iron%28III%29_chloride) |
| <a id="s-an-02-007"></a>AN-02-007 | 一致 | pH が下がると OH⁻ は F⁻ よりずっと速く減るので、フルオロアパタイトのほうが酸に強い。**補足**：溶解度積そのものが小さいことも理由に挙がる。照合のあと、解説にも足した | 本文 | [PMC7339990](https://pmc.ncbi.nlm.nih.gov/articles/PMC7339990/) |
| <a id="s-bc-03-007"></a>BC-03-007 | 一致 | 2.5 は、2電子あたり H⁺ 10個、ATP 1個に H⁺ 4個とした値。c リングが8個の脊椎動物では 10/3.67 = 2.73 になる | 本文 | [Wikipedia: P/O ratio](https://en.wikipedia.org/wiki/P/O_ratio) |
| <a id="s-or-10-009"></a>OR-10-009 | 一致 | γ 水素の移動とともに α–β 結合が切れる（「β 開裂」とも呼ぶ） | 検索の要約 | [JoVE: McLafferty rearrangement](https://app.jove.com/tr/v/13043)<br>[Wikipedia: McLafferty rearrangement](https://en.wikipedia.org/wiki/McLafferty_rearrangement) |
| <a id="s-x-01-009"></a>X-01-009 | 一致 | メタンの寿命は約9.5年、消失は年 約520 Tg で、放出は問題の 500 Tg とほぼ同じ。前の「放出が約2倍」は誤りだった。速度定数の式 2.45×10⁻¹² exp(−1775/T) で計算すると、298 K で 6.3×10⁻¹⁵、272 K で 3.6×10⁻¹⁵（寿命 約8.8年）になる | 本文と計算 | [NOAA: CarbonTracker-CH4](https://gml.noaa.gov/ccgg/carbontracker-ch4/documentation_chem.html)<br>[arXiv: 1210.6885](https://arxiv.org/pdf/1210.6885) |
| <a id="s-in-01-005"></a>IN-01-005 | 一致 | 金の 6s の収縮は、内殻との直交による間接的な効果ではなく、核の近くでの直接の相対論効果（1989年の論文の要旨）。前の記述は、この論文が「よく言われるが違う」とした説明だった | 検索の要約 | [J. Chem. Phys. 1989（オークランド大学の公開版）](https://researchspace.auckland.ac.nz/bitstream/handle/2292/7922/1.457082.pdf;sequence=3) |
| <a id="s-co-02-003"></a>CO-02-003 | 一致 | [Ti(H₂O)₆]³⁺ の吸収の極大は 499 nm で、紫色に見える。500 nm を「青緑〜緑」とする資料と「緑」とする資料がある | 本文（色の呼び方は検索の要約。元のページは今は開けない） | [LibreTexts: Colors of Complexes](https://chem.libretexts.org/Bookshelves/General_Chemistry/Map%3A_General_Chemistry_%28Petrucci_et_al.%29/24%3A_Complex_Ions_and_Coordination_Compounds/24.07%3A_Color_and_the_Colors_of_Complexes) |
| <a id="s-ki-05-001"></a>KI-05-001 | 一致 | 連鎖の H₂ + Cl₂ では量子収率が 10⁶ に達する。HI の光分解は 2 から始まる（機構を書くと連鎖ではない）ので、「1 を超えれば連鎖」とは言えない | 本文 | [デシュバンドゥ大学の講義資料](https://www.deshbandhucollege.ac.in/pdf/resources/1585206858_C%28H%29-IV-Physical-1.pdf)<br>[Wikipedia: Quantum yield](https://en.wikipedia.org/wiki/Quantum_yield) |
| <a id="s-or-06-006"></a>OR-06-006 | 一致 | 芳香環の C=C の π 電子が求核剤として、アシリウムイオンの C⁺ を攻撃する | 本文 | [カルガリー大学の講義資料](https://www.chem.ucalgary.ca/courses/351/Carey5th/Ch12/ch12-7.html) |
| <a id="s-or-07-003"></a>OR-07-003 | 一致 | K はシクロヘキサン 42、トルエン 10、THF 7.2、CDCl₃ 5.7、DMSO 2。4.0 は非極性溶媒の値ではなく、中くらいの極性の溶媒の範囲に入る | 本文 | [Wikipedia: Acetylacetone](https://en.wikipedia.org/wiki/Acetylacetone) |
| <a id="s-or-07-008"></a>OR-07-008 | 一致 | 水を除けば平衡が進む。方法の1つに「酸を多量に使う」が挙がっている。触媒が平衡定数を変えないことは一般の原理で、この資料には書かれていない | 本文 | [Wikipedia: Fischer–Speier esterification](https://en.wikipedia.org/wiki/Fischer%E2%80%93Speier_esterification) |
| <a id="s-po-02-005"></a>PO-02-005 | 一致 | ペンタンの配座では g⁺g⁻ が特に不安定。ポリエチレンのような高分子でも起こる | 本文 | [Wikipedia: Pentane interference](https://en.wikipedia.org/wiki/Pentane_interference) |
| <a id="s-or-09-007"></a>OR-09-007 | 一致 | どちらの転位も、脱離と移動が同時に起こるとされる。**補足**：光で起こすクルチウス転位はニトレンを通る。照合のあと、解説でも熱と光を分けた | 本文 | [Master Organic Chemistry](https://www.masterorganicchemistry.com/2017/09/19/hofmann-and-curtius-rearrangement/)<br>[Wikipedia: Curtius rearrangement](https://en.wikipedia.org/wiki/Curtius_rearrangement) |
| <a id="s-or-10-011"></a>OR-10-011 | 一致 | 質量の偶奇の関係は、共有結合が1本切れるごとに入れかわる。奇数の質量は N が奇数個のとき | 本文 | [Wikipedia: Nitrogen rule](https://en.wikipedia.org/wiki/Nitrogen_rule) |
| <a id="s-th-03-006"></a>TH-03-006 | 一致 | 水の熱膨張率は 20 ℃ で 2.07×10⁻⁴、25 ℃ で 2.57×10⁻⁴ K⁻¹。問題の 2.1×10⁻⁴ は 20 ℃ の値。κ_T は体積弾性率 2.15×10⁹ Pa の逆数 4.65×10⁻¹⁰ と合う | 本文と計算（体積弾性率は検索の要約） | [Engineering ToolBox: Water density](https://www.engineeringtoolbox.com/water-density-specific-weight-d_595.html) |
| <a id="s-qc-01-009"></a>QC-01-009 | 一致 | 熱中性子は 2.6〜0.9 Å（12〜100 meV）。代表の波長は資料により 1.8〜2 Å で、0.15 nm は平均の運動エネルギー 3/2 kT から計算した値（0.146 nm）。kT から計算すると 0.178 nm になる | 本文と計算 | [パウル・シェラー研究所](https://www.psi.ch/en/niag/neutron-physics)<br>[Wikipedia: Neutron temperature](https://en.wikipedia.org/wiki/Neutron_temperature) |
| <a id="s-sp-01-006"></a>SP-01-006 | 一致 | ΔJ = ±2 の理由は「1回転のあいだに分極率が2回同じ値に戻るから」 | 本文 | [Wikipedia: Rotational spectroscopy](https://en.wikipedia.org/wiki/Rotational_spectroscopy) |
| <a id="s-sp-03-010"></a>SP-03-010 | 一致 | 基底状態のブリーチは、励起で基底状態の分子が減って生じる信号。光退色は、色素が壊れて元に戻らない変化 | 本文 | [過渡吸収分光の論文（NSF PAR 10500130）](https://par.nsf.gov/servlets/purl/10500130)<br>[Wikipedia: Photobleaching](https://en.wikipedia.org/wiki/Photobleaching) |
| <a id="s-in-05-002"></a>IN-05-002 | 一致 | [B₆H₆]²⁻ は骨格電子対 7 で八面体。ニド形・アラクノ形は、そこから頂点を1つ・2つ除いた形 | 本文 | [カールトン大学の講義資料](https://carleton.ca/barrylab/wp-content/uploads/clusters.pdf)<br>[Wikipedia: PSEPT](https://en.wikipedia.org/wiki/Polyhedral_skeletal_electron_pair_theory) |

## 82問のほかに見てほしいもの

| 対象 | 内容 | 確認 |
|---|---|---|
| AN-03-006 の図 | 「硫酸酸性の水溶液 25.0 mL」が端で切れていたので、図の幅を広げた |  |
| BC-02-006 の図 | 「−0.040」の文字が直線に重なっていたので、位置を動かした |  |
| PO-01-009【非】 | **直していない**。解説の実測のゲル化点（約 0.765）の出典を見つけられなかった |  |

各回の点検の方法と、訂正のもとの記録は [autonomous-improvement-progress.md](autonomous-improvement-progress.md) の第3・5〜11回にある。
