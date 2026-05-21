# CS177 Lecture 12: Pairwise Sequence Alignment / 成对序列比对

## One-pass summary / 一遍速览
- 成对序列比对（pairwise alignment）把两条序列排齐，以最大化 identity；对于氨基酸序列，还要考虑 conservation，用来评估 similarity 和 possible homology。
- 核心术语：homology 是共同祖先导致的相似；orthologs 来自物种分化；paralogs 来自基因复制；identity 是完全不变；similarity 包括 identity plus conservation。
- Alignment raw score 由 matches、mismatches、gap open penalties、gap extension penalties 相加得到；gap scores 通常为负。
- DNA scoring 比较简单；protein scoring 可基于 chemical/physical similarity 或 observed substitution frequencies。
- PAM 和 BLOSUM 都是 protein scoring matrices，核心思想都是 log-odds：比较 observed substitution/alignment rate 与 random model expected rate。
- Needleman-Wunsch 是 global alignment 的 dynamic programming；它在矩阵中扩展 optimal subpaths，再 traceback 得到 optimal full-length alignment。
- Smith-Waterman 是 local alignment；它加入 zero option，使负分路径停止，从而找到最佳 matching subsequences。
- BLAST 是 Smith-Waterman 的快速 heuristic alternative：先找 high-scoring words，再 scan/extend hits，最后 traceback 得到 gapped alignment。
- DEDAL 在 Smith-Waterman 框架上学习 pair-specific 和 position-specific 的 substitution/gap parameters。
- BLAST 结果评估使用 bit score、E-value 和 extreme value distribution；关键公式是 $E=Kmn e^{-\lambda S}$。

## Core concepts / 核心概念
### Pairwise sequence alignment / 成对序列比对
- 定义 Definition: Pairwise alignment 是把两条序列排齐，以达到 maximal identity；氨基酸序列还考虑 conservation。
- 解释 Explanation: 目的在于评估 similarity 的程度和 homology 的可能性；讲义称它是 bioinformatics 中最基础的操作。
- 符号/公式 Symbols / formulas: 这里没有单一公式；目标是在选定 scoring system 下最大化 identity/conservation。
- 例子 Example: 讲义展示 human beta globin (query) 与 myoglobin (subject) 的 pairwise alignment。
- 易混/考点 Common confusion / test cue: 它不仅用于序列比较，还用于判断 protein/gene 是否结构或功能相关、识别 shared domains/motifs、作为 BLAST searching 基础、分析 genomes。

![Pairwise alignment example between human beta globin and myoglobin](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p007.png>)

### Alignment terminology / 比对术语
- 定义 Definition: Homology 是 attributed to descent from a common ancestor 的 similarity。
- 解释 Explanation: Orthologs 是不同物种中由 speciation 产生的 homologous sequences；paralogs 是同一物种内由 gene duplication 产生的 homologous sequences。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: Ortholog/paralog tree 用分支事件区分 speciation 与 gene duplication。
- 易混/考点 Common confusion / test cue: Identity 指 nucleotide/amino acid sequences 的 invariant 程度；similarity 基于 identity plus conservation；conservation 指某位置改变但保留原 residue 的 physico-chemical properties。

![Orthologs and paralogs in a tree](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p006.png>)

### Alignment scoring and gaps / 比对评分与空位
- 定义 Definition: Alignment scoring 为 aligned residues 分配分数，并相加得到 total raw score。
- 解释 Explanation: 分数组成包括 matches、mismatches、gap open penalties、gap extension penalties。
- 符号/公式 Symbols / formulas: Raw score 是所选 residue scores 与 gap scores 的总和；讲义这里没有给唯一通用公式。
- 例子 Example: Gap 是 letter 与 null 配对的位置。
- 易混/考点 Common confusion / test cue: Gap scores 通常为负；gap creation 和 gap extension 分开，是因为一次 mutational event 可能造成多残基 insertion/deletion，所以 gap 的存在比 gap 长度更重要。

### DNA and protein scoring functions / DNA 与蛋白评分函数
- 定义 Definition: Scoring function 规定 residue substitutions 的 reward 或 penalty。
- 解释 Explanation: DNA 只有 4 个 nucleotides，因此评分简单；讲义例子包括 BLAST matrix 和 transition/transversion matrix。
- 符号/公式 Symbols / formulas: Transition/transversion matrix 对 purine-to-purine $(A/G)$ replacement 给 mild penalty，对 pyrimadine-to-pyrimadine $(C/T)$ 也类似。
- 例子 Example: Protein scoring 中，如果 nonpolar amino acid 替换为另一个 nonpolar amino acid，physical/chemical-property 评分会给更高分。
- 易混/考点 Common confusion / test cue: Protein scoring 常见两类依据：chemical/physical similarity 与 observed substitution frequencies。

### PAM scoring matrices / PAM 评分矩阵
- 定义 Definition: PAM 是 Point Accepted Mutation；accepted point mutation 指 residue substitution 不改变蛋白功能或不致死，因此被 natural selection 接受。
- 解释 Explanation: 两条序列 $S_1$ 与 $S_2$ 若可通过平均每 100 residues 发生 1 个 accepted point mutation 互相转换，则称为 1 PAM diverged。
- 符号/公式 Symbols / formulas:
  $$\delta(a,b)=\log_{10}\frac{O_{a,b}}{E_{a,b}}$$
  其中 $O_{a,b}$ 是 substituting $a$ by $b$ or $b$ by $a$ 的 observed frequency，$E_{a,b}$ 是 expected frequency；PAM-1 中 $O_{a,a}=99/100$，$a\ne b$ 时 $O_{a,b}=F_{a,b}/(100\sum_x\sum_y F_{x,y})$，且 $E_{a,b}=f_a f_b$。
- 例子 Example: 讲义例子：$F_{A,G}=3$，$F_{A,L}=1$，$f_A=f_G=10/63$，$O_{A,G}=3/(100*2*6)=0.0025$，$E_{A,G}=(10/63)(10/63)=0.0252$，所以 $\delta(A,G)=\log(0.0025/0.0252)=-1.00346$。
- 易混/考点 Common confusion / test cue: PAM matrix 从 ungapped、high-similarity amino acid alignments 构建，通常 $>85\%$；PAM-$n$ 由 PAM-1 extrapolation 得到，若 $M_{a,b}=O_{a,b}/f_a$，entry 为 $\log(M^n(a,b)/f_b)$。

![PAM-1 matrix formula and worked example](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p016.png>)

### BLOSUM scoring matrices / BLOSUM 评分矩阵
- 定义 Definition: BLOSUM 是 BLOck SUbstitution Matrix，直接从 observed local alignments 构建。
- 解释 Explanation: PAM 对 evolutionary divergent sequences 效果不好，因为它依赖 extrapolation；BLOSUM 使用 non-redundant protein family groups 的 multiple alignments，从 conserved nongapped blocks 统计。
- 符号/公式 Symbols / formulas:
  $$\delta(a,b)=\frac{1}{\lambda}\ln\frac{O_{ab}}{f_a f_b}$$
  其中 $O_{ab}$ 是 $a$ 与 $b$ observed to align together 的概率，$f_a,f_b$ 是 residue frequencies，$\lambda$ 是 normalization constant。
- 例子 Example: 讲义 block 中共有 $7*9=63$ residues，其中 9 个 A 和 10 个 G，因此 $f_A=9/63$、$f_G=10/63$；共有 $\binom{9}{2}=189$ aligned residue pairs，其中 23 个 $(A,G)$ pairs，所以 $O_{AG}=23/189$；当 $\lambda=0.347$，$\delta(A,G)=4.54$。
- 易混/考点 Common confusion / test cue: BLOSUM $p$ 通过 merging sequences with no less than $p\%$ identity 得到；BLOSUM62 来自至少 $62\%$ identity 的序列，是 NCBI BLAST 2.0 默认矩阵；entries 被 rounded to integers。

![BLOSUM log-odds scoring example](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p019.png>)

![BLOSUM62 scoring matrix](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p020.png>)

### Global vs local alignment / 全局比对与局部比对
- 定义 Definition: Global alignment 从两条序列的一端延伸到另一端；local alignment 在两条序列内部寻找最佳 matching regions/subsequences。
- 解释 Explanation: 讲义先讲 Needleman-Wunsch global algorithm，再讲 Smith-Waterman local algorithm，最后介绍 BLAST 作为 Smith-Waterman 的 heuristic version。
- 符号/公式 Symbols / formulas: 这里没有单一比较公式；区别是 full end-to-end path 与 best subsequence path。
- 例子 Example: Local alignment 几乎总用于 database searches，例如 BLAST，也适合找 domains 或 limited regions of homology。
- 易混/考点 Common confusion / test cue: Smith-Waterman 更 rigorous 且 optimal；BLAST/FASTA 更快但 less thorough。

### Needleman-Wunsch global alignment / Needleman-Wunsch 全局比对
- 定义 Definition: Needleman-Wunsch 是用于 optimal global sequence alignment 的 dynamic programming algorithm。
- 解释 Explanation: 两条序列分别放在矩阵 x/y axes 上；算法通过 extending optimal subpaths 填矩阵，再 traceback 得到 optimal path。
- 符号/公式 Symbols / formulas: 两序列对齐有 4 种 outcomes：identity（diagonal）、mismatch（diagonal）、gap in one sequence（vertical move）、gap in the other sequence（horizontal move）。每个 cell 比较来自 upper-left、left、top 的分数，并按需加入 gap penalty。
- 例子 Example: 讲义 traceback example 的最终 alignment 包含 gaps：sequence 1 `FKHMED-P-L-E` 与 sequence 2 `F--M-DTPLNE`。
- 易混/考点 Common confusion / test cue: N-W 保证找到 optimal alignment(s)，但不是枚举所有 possible alignments；它通过 incrementally extending optimal subpaths 完成搜索。

![Traceback of Needleman-Wunsch optimal path](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p032.png>)

### Smith-Waterman local alignment / Smith-Waterman 局部比对
- 定义 Definition: Smith-Waterman 是用于 optimal local sequence alignment 的 dynamic programming algorithm。
- 解释 Explanation: 它构建大小为 $(m+1,n+1)$ 的 matrix，并要求 scoring matrix 中没有负值，即 $S\ge 0$。
- 符号/公式 Symbols / formulas: 每个 cell score 是四者最大值：$s(i-1,j-1)$ 加 $[i,j]$ 的 match/mismatch score；$s(i,j-1)$ 减 gap penalty；$s(i-1,j)$ 减 gap penalty；$0$。
- 例子 Example: 讲义示例突出 local alignment region，如 sequence 1 `GCC-UCG` 与 sequence 2 `GCCAUUG`。
- 易混/考点 Common confusion / test cue: 第 4 项 zero 不在 Needleman-Wunsch 中；它让 local alignment 可以停止 poor path，而不被迫全长对齐。

![Smith-Waterman recurrence with zero option](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p036.png>)

![Smith-Waterman local alignment example](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p037.png>)

### Smith-Waterman use and heuristic alternatives / 使用场景与启发式替代
- 定义 Definition: Smith-Waterman 是 rigorous optimal local alignment；FASTA 和 BLAST 是 rapid heuristic versions。
- 解释 Explanation: Smith-Waterman 慢，因为所需 space/time 与两条序列长度乘积成正比，或与 query 对整个 database 的乘积成正比。
- 符号/公式 Symbols / formulas: 讲义只说明 proportional to the product，没有给 Big-O。
- 例子 Example: Galaxy 提供 EMBOSS `needle` 和 `water`；EBI 提供 needle/water；SSEARCH 可做 rigorous Smith-Waterman local alignment；NGS aligners 在 specialized steps 中使用 Smith-Waterman。
- 易混/考点 Common confusion / test cue: Gotoh (1982) 与 Myers and Miller (1988) 改进了算法时间/空间，但 BLAST/FASTA 仍被作为快速替代。

### BLAST algorithm / BLAST 算法
- 定义 Definition: BLAST (Basic Local Alignment Search Tool) 可快速把 query sequence 或 accession 与 database 比较。
- 解释 Explanation: 核心思想是只关注包含 word pair 的 segment pairs，其中 word length 为 $w$，score 至少为 threshold $T$。
- 符号/公式 Symbols / formulas: 三个 phases：compile word pairs above threshold $T$；scan database for matches and extend；traceback to generate gapped alignment。
- 例子 Example: Query segment `FSGTWYA` 用 $w=3$ 可生成 `FSG`, `SGT`, `GTW`, `TWY`, `WYA` 等 words。若 $T=11$，above-threshold examples 包括 `GTW:6+5+11=22`，`GSW:6+1+11=18`，`ATW:0+5+11=16`，`NTW:0+5+11=16`，`GTY:6+5+2=13`；below-threshold examples 包括 `GNW=10`、`GAW=9`。
- 易混/考点 Common confusion / test cue: Phase 2 输出 HSPs (High-scoring Segment Pairs)；Phase 3 可在 adjacent HSPs 间做 banded Smith-Waterman，应用 composition-based statistics，基于 $\lambda,K$ 调整 E-value，并生成 continuous gapped alignment。

![BLAST three-phase search workflow](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p042.png>)

![BLAST neighborhood word threshold example](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p044.png>)

### BLAST parameters / BLAST 参数
- 定义 Definition: BLAST parameters 调节 sensitivity 与 speed，尤其是 threshold $T$ 和 word size $w$。
- 解释 Explanation: Threshold $T$ 可修改；BLASTP 默认 $T=11$。
- 符号/公式 Symbols / formulas: BLASTN 常用 word sizes 为 $w=7,11,15$。
- 例子 Example: 改变 word size 类似改变 thresholds；$w=15$ 比 $w=11$ 或 $w=7$ 给出 fewer matches，但速度更快。
- 易混/考点 Common confusion / test cue: 更大的 word size 不一定更好；它用 sensitivity 换 speed。

### DEDAL / 深度嵌入与可微比对
- 定义 Definition: DEDAL 是 deep embedding and differentiable alignment。
- 解释 Explanation: 它建立在 standard Smith-Waterman 上，但提供 flexible parameterization of scoring function，适配每个 sequence pair 和每个 position。
- 符号/公式 Symbols / formulas: Transformer encoder network $T_{\Phi}$ 得到 continuous representation；parameterizer $P_{\beta}$ 将 representations 转为 Smith-Waterman 使用的 substitution score $S$、gap open $O$、gap extend $E$ parameter matrices。
- 例子 Example: Training 时 $T_{\Phi}$ embedding 输入序列，$P_{\beta}$ 产生参数矩阵，differentiable SW 计算 alignment，并用 known alignments 端到端优化；testing 时同样先算 embeddings 和 $S/O/E$，再用 standard SW 得到 optimal alignment 和 score。
- 易混/考点 Common confusion / test cue: DEDAL 针对 SW 的两个弱点：score path formulation 不够 flexible，以及 best alignment strongly depends on parameters；训练数据包括 known alignments 的 sequence pairs 和 large set of raw protein sequences。

![DEDAL training pipeline](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p050.png>)

![DEDAL testing pipeline](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p051.png>)

### BLAST raw scores and bit scores / 原始分数与比特分数
- 定义 Definition: Raw scores 由 substitution matrix 计算；bit scores 是 normalized scores。
- 解释 Explanation: Bit scores 可跨不同 searches 比较，因为它们归一化了不同 scoring matrices 和 database sizes 的影响。
- 符号/公式 Symbols / formulas:
  $$S'=\frac{\lambda S-\ln K}{\ln 2}$$
  $$E=mn2^{-S'}$$
  其中 $S'$ 是 bit score，$S$ 是 raw score，$\lambda,K$ 是统计参数。
- 例子 Example: 即使用不同 scoring matrices，bit score 也允许比较不同 database searches 的结果。
- 易混/考点 Common confusion / test cue: Raw score 本身不适合跨搜索直接比较；bit score 才是 normalized comparison quantity。

![Raw score to bit score and E-value formulas](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p056.png>)

### E-values, p-values, and significance / E 值、p 值与显著性
- 定义 Definition: Expect value $E$ 是 database search 中 expected by chance 的、score 大于等于 $S$ 的 alignments 数量。
- 解释 Explanation: p-value 是另一种 significance 表达，$p=1-e^{-E}$；E-values 被设计得更便于解释。
- 符号/公式 Symbols / formulas:
  $$p=1-e^{-E}$$
  $$E=Kmn e^{-\lambda S}$$
  其中 $S$ 是 score，$m,n$ 是两条序列长度，$\lambda,K$ 是 Karlin-Altschul statistics。
- 例子 Example: 当 $E=1$，预期会随机出现一个 similar score 的 match；数据库变大或变小，$E$ 也会相应变化。$E$ 在 1 到 10 左右比对应 p-values 更容易解释；very small E-values 与 p-values 非常接近。
- 易混/考点 Common confusion / test cue: Global alignments 的 statistics poorly understood；local alignments（包括 BLAST）statistics well understood，scores follow extreme value distribution (EVD) 而不是 normal distribution。$E$ 随 $S$ 增加指数下降；random sequences 的 alignment score 必须为负，否则长随机 alignment 会得到很高分。

![E-values and p-values comparison table](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p058.png>)

![Normal distribution versus extreme value distribution](<assets/CS177_Lecture12_PairwiseAlign/CS177_Lecture12_PairwiseAlign-p060.png>)
