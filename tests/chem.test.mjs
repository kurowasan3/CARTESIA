// 化学式・反応式・構造式（SMILES）の照合（js/chem.js と answer.js の formula・reaction・smiles）の回帰テスト
import { parseFormula, sameFormula, parseReaction, sameReaction, parseSmiles, sameStructure, formulaTeX } from '../js/chem.js';
import { parseSpec, checkField } from '../js/answer.js';

let fail = 0, n = 0;
function ok(cond, msg) { n++; if (!cond) { fail++; console.log('✗', msg); } }

// ---- 化学式：元素の数と電荷
const F = (a, b) => sameFormula(parseFormula(a), parseFormula(b));
ok(F('Fe2(SO4)3', 'Fe2S3O12'), '括弧の展開');
ok(F('SO4^2-', 'O4S^{2-}'), '電荷 ^2- と ^{2-}');
ok(F('SO4 2-', 'SO4^2-'), '空白のあとの電荷');
ok(F('NH4+', 'H4N^+'), '+1 の電荷');
ok(F('Fe3+', 'Fe^3+'), '単原子イオンの Fe3+ は 3+ と読む');
ok(!F('Fe3+', 'Fe^+'), 'Fe3+ と Fe^+ は別');
ok(F('CuSO4·5H2O', 'CuSO9H10'), '水和水');
ok(F('CuSO4*5H2O', 'CuSO4・5H2O'), '水和水の点の書き方');
ok(F('[Fe(CN)6]^4-', 'FeC6N6^4-'), '錯イオン');
ok(F('H_2O', 'H₂O'), '下付きの書き方');
ok(F('Fe^{3+}', 'Fe³⁺'), '上付きの書き方');
ok(!F('SO4^2-', 'SO4'), '電荷がちがう');
ok(!F('CO', 'Co'), 'CO と Co');
for (const bad of ['Xx2', 'h2o', 'Fe2(SO4', '', 'SO4^2-+']) {
  let threw = false; try { parseFormula(bad); } catch { threw = true; }
  ok(threw, `読めない化学式を拒む：「${bad}」`);
}
ok(formulaTeX('[Fe(CN)6]^4-') === '\\mathrm{\\lbrack Fe(CN)_{6}\\rbrack ^{4-}}', 'TeX にする');

// ---- 反応式：物質（順不同）と係数
const R = (a, b) => sameReaction(parseReaction(a), parseReaction(b));
ok(R('2H2 + O2 -> 2H2O', 'O2+2H2→2H2O').ok, '物質の順番と矢印の書き方');
ok(R('Cu^2+ + 2e- -> Cu', 'Cu^{2+}+2e^- -> Cu(s)').ok, '電子と状態の記号');
ok(R('H+ + OH- -> H2O', 'H++OH- -> H2O').ok, '空白なしのイオン');
ok(R('N2 + 3H2 <=> 2NH3', 'N2 + 3H2 -> 2NH3').ok, '平衡の矢印も同じ式として読む');
ok(R('1/2O2 + H2 -> H2O', 'H2 + 1/2 O2 -> H2O').ok, '分数の係数');
let r = R('4H2 + 2O2 -> 4H2O', '2H2 + O2 -> 2H2O');
ok(!r.ok && /最も簡単な整数/.test(r.error), '係数が定数倍だけちがうときは知らせる');
r = R('2H2O -> 2H2 + O2', '2H2 + O2 -> 2H2O');
ok(!r.ok && /逆/.test(r.error), '左辺と右辺が逆');
r = R('H2 + O2 -> H2O', '2H2 + O2 -> 2H2O');
ok(!r.ok && /係数/.test(r.error), '係数のまちがい');
ok(!R('2H2 + O2 -> 2H2O2', '2H2 + O2 -> 2H2O').ok, '物質のまちがい');

// ---- 構造式（SMILES）：つながりと H の数（結合次数の書き方・立体は問わない）
const S = (a, b) => sameStructure(parseSmiles(a), parseSmiles(b));
const same = [
  ['c1ccccc1', 'C1=CC=CC=C1', 'ベンゼン：芳香族とケクレ'], ['CCO', 'OCC', 'エタノール：書き始め'], ['CC(=O)O', 'OC(C)=O', '酢酸'],
  ['C[N+](=O)[O-]', '[O-][N+](C)=O', 'ニトロメタン'], ['c1ccncc1', 'C1=CC=NC=C1', 'ピリジン'],
  ['CC(=O)Oc1ccccc1C(=O)O', 'OC(=O)c1ccccc1OC(C)=O', 'アスピリン'], ['C/C=C/C', 'CC=CC', '立体は問わない'],
  ['c1ccc2ccccc2c1', 'C1=CC=C2C=CC=CC2=C1', 'ナフタレン'], ['[H]C([H])([H])[H]', 'C', '[H] を H の数にまとめる'],
  ['C[C@H](N)C(=O)O', 'CC(N)C(=O)O', 'アラニン：@ は問わない'], ['Br[Mg]c1ccccc1', 'c1ccccc1[Mg]Br', 'グリニャール試薬'],
  ['O=C1OC(=O)C2CC=CCC12', 'C1C=CCC2C1C(=O)OC2=O', 'ディールス＝アルダー付加物'], ['[Na+].[Cl-]', '[Cl-].[Na+]', 'イオンの組'],
  ['C1CC1', 'C1CC1', 'シクロプロパン'], ['C%10CC%10', 'C1CC1', '%nn の環番号'],
];
for (const [a, b, m] of same) ok(S(a, b), `同じ：${m}`);
// 同位体の指定は区別する。標識の位置が同じなら書き方によらず同じ
ok(S('[13CH3]CO', 'OC[13CH3]'), '同じ：1か所を 13C で標識したエタノール');
ok(S('[2H]C([2H])([2H])O', 'OC([2H])([2H])[2H]'), '同じ：メタノール-d3');
ok(!S('[13CH3]CO', 'CCO'), '別：13C 標識と標識なし');
ok(!S('[13CH3]CO', 'C[13CH2]O'), '別：13C の位置がちがう');
ok(!S('[2H]C([2H])([2H])O', 'CO'), '別：CD3OH と CH3OH');
ok(!S('CO[2H]', '[2H]CO'), '別：CH3OD と CH2DOH');
const diff = [
  ['CCO', 'COC', 'エタノールとジメチルエーテル'], ['Cc1ccccc1C', 'Cc1cccc(C)c1', 'o- と m-キシレン'],
  ['[NH3+]CC([O-])=O', 'NCC(=O)O', '双性イオンと中性形（H の数がちがう）'], ['CC=CC=O', 'C=CCC=O', '二重結合の位置'],
  ['CC(C)Br', 'CCCBr', '2-ブロモと1-ブロモ'], ['C1CCC1', 'C=CCC', 'シクロブタンと1-ブテン'], ['CC=C(C)C', 'C=C(C)CC', 'ザイツェフとホフマン'],
];
for (const [a, b, m] of diff) ok(!S(a, b), `ちがう：${m}`);
for (const bad of ['C(C', 'C1CC', 'CXC', 'C))', '[Qq]', '']) {
  let threw = false; try { parseSmiles(bad); } catch { threw = true; }
  ok(threw, `読めない SMILES を拒む：「${bad}」`);
}
const mf = (s) => { const f = parseSmiles(s).formula; return Object.keys(f.counts).sort().map(k => k + f.counts[k]).join('') + (f.charge ? ` 電荷${f.charge}` : ''); };
ok(mf('CC(=O)Oc1ccccc1C(=O)O') === 'C9H8O4', '分子式：アスピリン C9H8O4');
ok(mf('[NH4+]') === 'H4N1 電荷1', '分子式：アンモニウムイオン');
ok(mf('O=S(=O)(O)O') === 'H2O4S1', '分子式：硫酸（S の原子価 6）');
ok(mf('CS(C)=O') === 'C2H6O1S1', '分子式：DMSO（S の原子価 4）');

// ---- 入力用の答えの書式として
const sp = parseSpec('(1) 組成式：化学式 C2H4O ; 反応式 2H2 + O2 -> 2H2O\n(2) 構造式 CC=O | C=CO');
const [f1, f2] = sp.parts[0].fields, [f3] = sp.parts[1].fields;
ok(f1.kind === 'formula' && f1.label === '組成式' && f2.kind === 'reaction' && f3.kind === 'smiles' && f3.alts.length === 2, '書式の読み取り');
const chk = (f, t) => checkField(f, { mode: 'plain', text: t });
ok(chk(f1, 'C2OH4').ok === true, '化学式：元素の順番は問わない');
ok(chk(f1, 'C4H8O2').ok === false, '化学式：組成式と分子式は別');
ok(chk(f1, '化学式 C2H4O').ok === true, '化学式：「化学式」と書き足しても読む');
ok(chk(f2, 'O2 + 2H2 → 2H2O').ok === true, '反応式の入力');
ok(chk(f3, 'OC=C').ok === true && chk(f3, 'CC=O').ok === true, '構造式：どちらかの別解');
const e = chk(f3, 'C1CO1');
ok(e.ok === false && /分子式は合っています/.test(e.error), '構造式：異性体のときは知らせる');
ok(chk(f3, 'C(C').syntax === true, '構造式：読めない SMILES は書式の誤り');

console.log(`${n - fail}/${n} 通過`);
if (fail) process.exit(1);
