# CS177 Lecture 13: Multiple Sequence Alignment (MSA) / 多序列比对

## One-pass summary / 一遍速览
- 多序列比对（Multiple Sequence Alignment, MSA）是把 pairwise alignment 推广到 2 条以上蛋白质或核酸序列，用列（columns）表示同源残基/核苷酸的对应关系。
- MSA 的目标是最大化序列间相似性（similarity），但蛋白家族不一定只有一个“正确”比对；不同算法可能给出不同 gap pattern。
- MSA 常用于发现 homologs、conserved residues、motifs、domains、consensus sequences，也可作为数据库搜索对象，如 PFAM。
- 两个主要评分思路是 Sum-of-Pairs score（SP-score）和 distance to consensus；SP-score 把每一列中所有 pairwise scores 相加。
- 精确方法（exact methods）用 dynamic programming，能保证最优但只适合很少序列；MSA 的 minimum SP-score 问题是 NP-complete。
- 启发式方法（heuristic methods）包括 progressive、iterative、consistency-based、structure-based；ClustalW 是 progressive alignment 的代表。
- ClustalW 三步：pairwise alignments 得到 distance/similarity matrix；构建 guide tree；按 guide tree 顺序逐步加入序列。
- Progressive MSA 的重要考点是 order matters 和 “once a gap, always a gap” rule：早期 gap 通常会被保留。
- MSA Transformer 把 MSA 当作矩阵，交替做 row attention 和 column attention，并用 tied row attention 共享 row attention map。
- 附录的 profile HMM 从 MSA 学习 match/insert/delete states，可用于表示序列家族；HHblits 使用 HMM-HMM alignment 做快速迭代蛋白搜索。

## Core concepts / 核心概念
### Multiple Sequence Alignment (MSA) / 多序列比对
- 定义 Definition: MSA 是 pairwise sequence alignment 的推广，用于 2 条以上蛋白质或核酸序列。
- 解释 Explanation: 输入是多条序列和一个 alignment scoring method；输出是在序列之间确定 correspondences，使 similarity 最大化。
- 符号/公式 Symbols / formulas: 讲义这里没有给通用公式；核心约束是 homologous residues/nucleotides 要在整个序列长度上按列对齐。
- 例子 Example: 讲义用 5 个 globin proteins 的 MSA 展示 ClustalW、Praline、MUSCLE、ProbCons、T-COFFEE 会给出不同结果。
- 易混/考点 Common confusion / test cue: 这里的 MSA 被标为 global alignment；序列可以 partially 或 completely aligned，但列对应关系仍是核心输出。

![Five globin alignments and conserved histidine focus](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p005.png>)

### MSA properties / MSA 的性质
- 定义 Definition: MSA properties 描述为什么多序列比对没有唯一简单答案。
- 解释 Explanation: 讲义从 globin example 得出的结论是没有 single best approach to MSA，近年来有很多新程序出现。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 5 个 prominent MSA programs 对一个应当 aligned 的 critical histidine (H) residue 仍可能给出不同 alignment。
- 易混/考点 Common confusion / test cue: 一个 protein family 不一定只有一个 “correct” alignment；当两个蛋白只有 30% amino acid identity 时，约 50% individual amino acids 在结构上可 superposable。

![Different MSA programs produce different gap patterns](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p006.png>)

### MSA features and uses / MSA 特征与用途
- 定义 Definition: MSA features 是比对列中可观察到的保守性、motifs、secondary structure 和 indels pattern。
- 解释 Explanation: 高度 conserved residues 可能包括形成 disulfide bridges 的 cysteines；也可能看到 conserved transmembrane domain、secondary structure features、consistent insertions/deletions。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: BLAST output 可以呈现为 MSA，从中 reveal conserved residues or motifs；单个 query 也可搜索 MSA database，如 PFAM。
- 易混/考点 Common confusion / test cue: MSA 比 pairwise alignment 更 sensitive for detecting homologs；regulatory regions 的 consensus sequences 也可由 MSA 识别。

### Sum-of-Pairs score (SP-score) / 成对求和评分
- 定义 Definition: SP-score 是把一个 MSA 每列中所有 pairwise alignment scores 相加，再跨列相加的评分函数。
- 解释 Explanation: 通常假设 alignment score 是 column scores 的总和；对一列有 $k$ 条序列时，需要一个有 $k$ 个 arguments 的 column scoring function。
- 符号/公式 Symbols / formulas:
  $$SP\text{-}score(I,-,I,V)=p(I,-)+p(I,I)+p(I,V)+p(-,I)+p(-,V)+p(I,V)$$
  其中 $p(a,b)$ 是 substitution matrix 指定的 pairwise score，$p(a,-)$ 或 $p(-,a)$ 是 gap penalty，$p(-,-)=0$。
- 例子 Example: 若 $s(x,y)=+1$ when $x=y$，$s(x,y)=-1$ when $x \ne y$，gap penalty $g=-2$，讲义示例 MSA 的 column scores 为 $+6,0,-6,-4,-9,-6,-6,-3,-4,-4,+6,+6$，所以 $SP\text{-}score(M)=-24$。
- 易混/考点 Common confusion / test cue: SP-score 与 arguments 顺序无关，例如 $SP\text{-}score(I,-,I,V)=SP\text{-}score(V,I,I,-)$；$k$ 个 arguments 需要加入 $k(k-1)/2$ 个 pairwise scores。

![SP-score column formula](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p016.png>)

![SP-score worked MSA example](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p017.png>)

### Induced pairwise alignments / 诱导成对比对
- 定义 Definition: Induced pairwise alignments，也叫 projection of $M$，是从一个 MSA 中取出两条序列诱导出的 pairwise alignment。
- 解释 Explanation: MSA 的 SP-score 可等价看作所有 induced pairwise alignments 分数的总和。
- 符号/公式 Symbols / formulas:
  $$SP\text{-}score(M)=\sum_{j=2}^{k}\sum_{i=1}^{j-1} score(M_{ij})$$
  其中 $M_{ij}$ 是序列 $S_i$ 与 $S_j$ 由 MSA $M$ 诱导出的 pairwise alignment。
- 例子 Example: 讲义示例中 $score(M_{1,2})=2$，$score(M_{1,3})=-4$，$score(M_{1,4})=-9$，$score(M_{2,3})=1$，$score(M_{2,4})=-7$，$score(M_{3,4})=-7$，总和 $2-4-9+1-7-7=-24$。
- 易混/考点 Common confusion / test cue: 诱导 pairwise alignment 中删除全 gap 列后再评分；它解释了为什么一个 MSA 可以拆成多个 pairwise projections。

![Induced pairwise alignments and SP-score sum](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p019.png>)

### Distance to consensus / 到共识序列距离
- 定义 Definition: Distance to consensus 是用 MSA 与其 consensus string 的差异总数评价比对质量的方法。
- 解释 Explanation: 对 alignment $S=(s'_1,s'_2,\ldots,s'_k)$，consensus $c=c_1\ldots c_l$ 的 $c_j$ 是第 $j$ 列最高频 symbol，即 majority voting。
- 符号/公式 Symbols / formulas: distance 是所有列中与 consensus character 不同的 characters 数量之和；smaller distance means better alignment。
- 例子 Example: 对 $s_1=AATGCT$，$s_2=ATTC$，$s_3=TCC$ 的示例 alignment，consensus 为 $AATTCT$，distance 为 $1+2+1+1+0+2=7$。
- 易混/考点 Common confusion / test cue: 这不是 SP-score；它先生成 consensus，再计算与 consensus 的差异。

![Distance to consensus worked example](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p020.png>)

### Other MSA scoring functions / 其他 MSA 评分函数
- 定义 Definition: 除 SP-score 和 distance to consensus 外，还有 reference-based、evolution-based、information theory-based 的评分。
- 解释 Explanation: TC Score 评估 reference alignment 中 perfectly aligned columns 的比例；Q Score 评估 reference 中 correctly aligned residue pairs 的比例。
- 符号/公式 Symbols / formulas: Column entropy $H$ 用于衡量每列 conservation；high entropy 表示 diverse residues/weak signal，low entropy 表示 conserved/strong signal。
- 例子 Example: CS Score (Circular Sum Score) 不对所有 pairs 求和，而是只沿 guide tree 定义的 circular order 求和。
- 易混/考点 Common confusion / test cue: TC/Q 需要 gold-standard reference MSA；CS Score 需要 phylogenetic tree；column entropy 不需要 reference MSA。

### Exact MSA methods / 精确方法
- 定义 Definition: Exact methods 使用 dynamic programming，并保证找到 optimal solutions。
- 解释 Explanation: 它们只对很少的 sequences 可行，因为计算量随序列数快速爆炸。
- 符号/公式 Symbols / formulas: 讲义给出计算时间 $O(2^N L^N)$，其中 $N$ 是 sequences 数量，$L$ 是 average sequence length。
- 例子 Example: 当 $N$ 增加时，$L^N$ 项使方法很快不可用。
- 易混/考点 Common confusion / test cue: MSA with minimum sum-of-pair (SP) score 已被证明是 NP-complete（Lusheng Wang and Tao Jiang, 1994）。

### Heuristic MSA methods / 启发式方法
- 定义 Definition: Heuristic methods 不保证全局最优，但通过结构化策略快速产生可用 MSA。
- 解释 Explanation: Progressive methods 用 guide tree 决定如何逐个 combine pairwise alignments；iterative methods 先求 sub-optimal solution 再不断修改直到 converges；consistency-based methods 用正在生成的 MSA 信息指导 pairwise alignments；structure-based methods 使用 3D structure 信息提升准确度。
- 符号/公式 Symbols / formulas: Consistency rule: 若 residue $x_i$ aligns with $z_k$ 且 $z_k$ aligns with $y_j$，则 $x_i$ should align with $y_j$。
- 例子 Example: Progressive: ClustalW；Iterative: IterAlign, Praline, MUSCLE；Consistency-based: T-COFFEE, Prrp, DiAlign, ProbCons, MAFFT；Structure-based: Praline, T-COFFEE module Expresso。
- 易混/考点 Common confusion / test cue: Guide tree 相关于 phylogenetic tree，但在 ClustalW 里 guide tree is not exactly a phylogenetic tree。

![Heuristic MSA method categories and examples](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p024.png>)

### ClustalW overview / ClustalW 总览
- 定义 Definition: ClustalW 是 straightforward progressive alignment strategy。
- 解释 Explanation: 它按照 pre-computed guide tree 指示的顺序，把 sequences one by one 加入 growing multiple alignment。
- 符号/公式 Symbols / formulas: 基本流程三步：determine distances between sequences；construct guide tree；add sequences according to guide tree order。
- 例子 Example: Step 1 中每条 sequence 与其他 sequence 做 pairwise alignment 并计算 distance/similarity matrix。
- 易混/考点 Common confusion / test cue: ClustalW 有多个网站实现，讲义列出 EMBL/EBI、clustal.org、genome.jp、npsa-prabi 等。

### ClustalW Step 1: distance matrix / 距离矩阵
- 定义 Definition: Distance/similarity matrix 汇总 pairwise comparisons 后的相似程度。
- 解释 Explanation: 每个数表示 exact matches 数量除以 sequence length（ignoring gaps）；数值越高，说明两条序列越 closely related。
- 符号/公式 Symbols / formulas: 讲义示例用 identity fraction，例如 sequence A 与 B 是 $87\%$ identical。
- 例子 Example: 示例矩阵里 $A$ 和 $B$ 的相似度为 $0.87$，$A$ 和 $C$ 为 $0.59$，$B$ 和 $C$ 为 $0.60$。
- 易混/考点 Common confusion / test cue: Step 1 的目的不是最终 MSA，而是为 guide tree 提供距离/相似度信息。

![ClustalW Step 1 distance matrix](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p028.png>)

### ClustalW Step 2: guide tree / 引导树
- 定义 Definition: Guide tree 是用 similarity/distance matrix 构建的树，用于决定 sequence 添加顺序。
- 解释 Explanation: Branch length 与 estimated divergence 成比例；例如 A 和 B 的 divergence 可由 $1-0.87=0.13$ 表示。
- 符号/公式 Symbols / formulas: 讲义图中 A-B branch length proportional to estimated divergence between A and B $(0.13)$。
- 例子 Example: 因为 A 与 B 最相近，所以先 align A and B，再加入 C。
- 易混/考点 Common confusion / test cue: Guide tree 不是严格 phylogenetic tree；它主要服务于 progressive alignment order。

![ClustalW Step 2 guide tree from similarity matrix](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p029.png>)

### ClustalW Step 3: progressive alignment / 逐步比对
- 定义 Definition: Progressive alignment 按 guide tree 的 branch order 将序列逐步加入 MSA。
- 解释 Explanation: 在 closely aligned sequences 中，gaps 被赋予更重权重；随着 alignment 走向 longer branches，ClustalW 会改用更 divergent scoring matrices。
- 符号/公式 Symbols / formulas: Branch length 被用来决定使用哪个 amino acid scoring matrix，并贡献到 alignment score。
- 例子 Example: A 和 B 先 align，之后把 C 加入已有 alignment。
- 易混/考点 Common confusion / test cue: Order matters；同一组短句按不同 guide tree 顺序加入，会得到不同 gap placement。

![ClustalW Step 3 progressive alignment](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p030.png>)

![Progressive MSA order matters example](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p031.png>)

### ClustalW refinements / ClustalW 的改进机制
- 定义 Definition: ClustalW 通过 sequence weights、matrix choice、position-specific gap penalties 改善 MSA 准确度。
- 解释 Explanation: Very closely related sequences 得到较低权重，distantly related sequences 得到较高权重。
- 符号/公式 Symbols / formulas: 讲义给出 matrix choice 例子：PAM20 对 $80$-$100\%$ identity，PAM60 对 $60$-$80\%$，PAM120 对 $40$-$60\%$，PAM350 对 $0$-$40\%$。
- 例子 Example: Conserved sequences 和 divergent sequences 的存在会影响 scoring matrix 选择。
- 易混/考点 Common confusion / test cue: ClustalW 的 W 对应 weighting 相关思想；不要只记 progressive，还要记 sequence weighting、position-specific gap penalties、weight matrix choice。

![ClustalW sequence weighting and matrix choice](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p033.png>)

### “Once a gap, always a gap” rule / 一旦 gap 就保留
- 定义 Definition: “Once a gap, always a gap” 指 progressive MSA 中早期加入的 gap 通常不会在后续被重新移动。
- 解释 Explanation: Where gaps are added 是关键问题；gaps 常先加入最接近的两条 sequences。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 如果后续改变 initial gap choices，等于给 distantly related sequences 更高权重；保持 initial gaps 表示相信这些 gaps 更 believable。
- 易混/考点 Common confusion / test cue: 这解释了 progressive methods 为什么对早期 alignment error 敏感。

![Once a gap always a gap rule](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p034.png>)

### Toy ClustalW example / ClustalW 玩具例子
- 定义 Definition: 讲义附录用 4 条 sequences 展示 ClustalW 从 distance matrix 到 final MSA 的完整流程。
- 解释 Explanation: 先用 dynamic programming 产生 induced pairwise alignments 和 similarity matrix，再从 similarity matrix 得到 distance matrix 和 guide tree，最后逐步 align。
- 符号/公式 Symbols / formulas: 使用 $s(x,y)=+1$ if $x=y$，$s(x,y)=-1$ if $x \ne y$，gap penalty $g=-2$。
- 例子 Example: $score(M_{1,2})=5$，$score(M_{1,3})=-1$，$score(M_{1,4})=-7$；相似度示例包括 $M_1,M_2=7/9=0.78$。
- 易混/考点 Common confusion / test cue: 附录里 Step 3 用 profile/profile 或 alignment/sequence 的 dynamic programming 思想继续合并，不是重新从零做所有全局组合。

![Toy ClustalW Step 1 distance matrix](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p044.png>)

![Toy ClustalW guide tree](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p046.png>)

![Toy ClustalW final progressive dynamic programming](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p050.png>)

### MSA and AlphaFold2 preview / MSA 与 AlphaFold2
- 定义 Definition: MSA 是 AlphaFold2 (AF2) 中用于 protein structure prediction 的关键输入类型之一。
- 解释 Explanation: 讲义强调一个 key intuition：从 evolution 判断 protein structure。
- 符号/公式 Symbols / formulas: 无。
- 例子 Example: 讲义页展示 AF2 有三类 input，并把 MSA 放在 protein structure prediction 语境下。
- 易混/考点 Common confusion / test cue: 这里是对下一讲/深度学习模型的预告，不展开 AF2 算法细节。

![MSA is key for AlphaFold2 preview](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p036.png>)

### Two paradigms of unsupervised learning from protein sequences / 蛋白序列无监督学习两范式
- 定义 Definition: 讲义列出从 protein sequences 学习结构/功能的两个 unsupervised paradigms。
- 解释 Explanation: Paradigm 1 对每个 evolutionary related sequence family/MSA 单独拟合模型；Paradigm 2 在 millions of diverse sequences 上训练 shared-parameter protein language models (pLMs)。
- 符号/公式 Symbols / formulas: Paradigm 1 例子是 Markov Random Field in the form of a Potts model，用 aligned sequences 提取 co-evolutionary signals。
- 例子 Example: Paradigm 2 例子是 Meta/Facebook 的 Transformer-based pLMs ESM (Evolutionary Scale Modeling)。
- 易混/考点 Common confusion / test cue: MSA Transformer 结合了这两种范式：利用 MSA family 信息，同时用大规模 neural network 共享参数。

### MSA Transformer / MSA Transformer
- 定义 Definition: MSA Transformer 是把 MSA 作为输入的 unsupervised protein language model，用于 protein structure prediction tasks。
- 解释 Explanation: 它结合 protein family/MSA 的 co-evolution 信息和 large pLM 的 shared-parameter learning。
- 符号/公式 Symbols / formulas: 关键机制包括 axial attention、tied row attention、masked language modeling objective。
- 例子 Example: 训练时在 many protein families 上使用 masked language modeling variant；结果可用于 unsupervised contact prediction。
- 易混/考点 Common confusion / test cue: 讲义结论是它是 unsupervised protein language model，不是 supervised structure-label-only model。

### Axial attention and tied row attention / 轴向注意力与共享行注意力
- 定义 Definition: Axial attention 把 MSA 当成矩阵，先沿 rows 再沿 columns 迭代做 attention，而不是对所有 tokens 全局 attention。
- 解释 Explanation: Row attention 在一条 sequence 内跨 positions 交换信息；column attention 在同一 residue position 的不同 sequences 间交换信息。
- 符号/公式 Symbols / formulas: Tied row attention 让所有 sequences share the same row attention map；在计算 attention 前 sum queries and keys from all sequences。
- 例子 Example: 对大型 MSA，axial attention 让处理 computationally feasible；tied row attention 强制模型学习 shared contact patterns across sequences。
- 易混/考点 Common confusion / test cue: 结果是 lower memory usage 和 much higher contact prediction accuracy；不要把 row attention 和 column attention 的信息流方向混淆。

![Axial attention and tied row attention](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p039.png>)

![MSA Transformer unsupervised contact prediction result](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p040.png>)

### Profile HMMs / Profile 隐马尔可夫模型
- 定义 Definition: Profile HMMs 是 amino acid sequence families 的模型。
- 解释 Explanation: 它们有特殊结构，包括 match、insert、delete states 和 special transition structure；参数从给定 MSA 估计。
- 符号/公式 Symbols / formulas: Special cases of profiles 包括 PWMs (position weight matrices) 和 PSSMs (position specific scoring matrices)。
- 例子 Example: Profile HMM 可用来检查 new sequences 与该 family represented by the profile 的关系。
- 易混/考点 Common confusion / test cue: Viterbi、Forward、Backward、Baum-Welch 等 HMM algorithms 都可适配到 profile HMM；有 global alignment 与 local alignment 结构。

![Profile HMM standard structure](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p053.png>)

### Learning profile HMMs from MSAs / 从 MSA 学习 Profile HMM
- 定义 Definition: 从 MSA 学习 profile HMM 是把 conserved columns 映射为 match states 并估计 transition/emission probabilities。
- 解释 Explanation: 输入是同一 sequence family 的 multiple alignment $X$；Step 1 选择 alignment $X$ 中的若干列 $1,\ldots,L$ 作为 backbone，对应 profile HMM 的 match states $M_1,\ldots,M_L$。
- 符号/公式 Symbols / formulas: 选择 best conserved columns, with no gap；Step 2 估计 $A_{kl}$ 和 $E_k(b)$，其中 $A_{kl}=(count\ of\ transitions\ k\to l\ in\ X)+1$，$E_k(b)=(count\ of\ emissions\ of\ b\ from\ state\ k\ in\ X)+1$，这里使用 Laplace rule / pseudocount 1。
- 例子 Example: 讲义示例从 7 条 globin protein sequences 的 MSA 中选 10 列，starred columns 会被当作 profile HMM 中的 matches。
- 易混/考点 Common confusion / test cue: Emission probabilities 用每个 match state 对应 amino acids 旁的 bars 表示；transition probabilities 用线条粗细表示；insert states 中显示 $I\to I$ transition probabilities。

![Learning profile HMM from globin MSA](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p055.png>)

### HHblits / HMM-HMM 快速迭代搜索
- 定义 Definition: HHblits 是 lightning-fast iterative protein sequence searching by HMM-HMM alignment。
- 解释 Explanation: 它把 alignment 翻译成 column states 序列，并需要覆盖整个 sequence space 的 HMM database。
- 符号/公式 Symbols / formulas: 讲义提到 HHblits 使用 an alphabet of 219 letters，并把 profile-profile comparison 实现为 sequence-to-profile comparison。
- 例子 Example: UniProt20_2012_06 示例中，15 million sequences 经 kClust clustering 得到 2.6 million clusters 的 HMMs database。
- 易混/考点 Common confusion / test cue: 速度对比中 one iteration median：HHblits 31 s，PSI-BLAST 1 min 7 s，HMMER3 2 min 57 s；average：HHblits 1 min 13 s，PSI-BLAST 1 min 26 s，HMMER3 5 min 8 s。

![HHblits translates alignment into column states](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p057.png>)

![HHblits HMM database construction](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p058.png>)

![HHblits workflow and speed comparison](<assets/CS177_Lecture13_MSA/CS177_Lecture13_MSA-p059.png>)
