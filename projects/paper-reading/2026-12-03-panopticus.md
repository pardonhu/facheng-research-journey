# Panopticus：实验怎样分清适应粒度、评价指标与决策误差

日期：2026-12-03。本文属于[当日研读](2026-12-03.md)。

论文：Jeho Lee, Chanyoung Jung, Jiwon Kim, Hojung Cha. *Panopticus: Omnidirectional 3D Object Detection on Resource-constrained Edge Devices*. ACM MobiCom 2024，15页，DOI [10.1145/3636534.3690688](https://doi.org/10.1145/3636534.3690688)。依据[会议主会日程](https://www.sigmobile.org/mobicom/2024/program.html)、[作者论文列表](https://lovelyzzkei.github.io/publications/)及[作者公开全文](https://arxiv.org/pdf/2410.01270)核对。公开稿首页含正式会议信息与相同DOI；以下位置采用PDF页码。

实际阅读正文第1–13页，覆盖预实验、模型、调度、实现、完整实验与讨论；实看第10、12页渲染，核对图10、11、15及表5。参考文献用于定位近邻，未逐篇复核引用。没有复现模型训练或设备推理。

## 问题、缺口、观察、方法、证据、边界

| 项目 | 内容与位置 |
| --- | --- |
| 问题 | 资源受限设备要在一轮时限内处理周围全部视角，获得三维目标位置与运动信息。§1，第1–2页。 |
| 缺口 | 统一使用较小网络会损失复杂视角精度；所有视角都用大网络又超时。缺少能在同一帧中为各视角分配不同推理能力的实现。§3.2–3.3，第4–5页。 |
| 观察 | 模型收益随物体距离、速度和视角变化。同一场景的两个视角也可能需要不同处理能力，整帧只有一个配置会浪费这种差异。图4–5。 |
| 方法 | 将主干、深度估计与时序融合组成16种检测分支，另有1种跟踪预测分支。根据上一时刻目标状态预测下一帧分布与各分支得分，用整数规划为各视角选择分支；部署前删去超出设备约束的模块。§5–6，第6–8页。 |
| 证据 | 三种Jetson设备、nuScenes独立测试集与自建360°数据。图10比较性能—时延；图11固定33 ms目标比较场景；图15单列预测误差、期限达成比例与跟踪分支消融。§8，第9–12页。 |
| 边界 | 当前实现假定单任务运行；目标时延由预测值约束，图15报告跨设备平均94%的期限达成比例。自建数据筛除了LiDAR点很少的目标，检测网络未在该数据上重训，运动网络进行了重训。§8.1、8.5、10。 |

## 重点一：把“为什么快”变成有区分力的对照

选这一维度，因为作者提出了一个比固定小模型更强的对照：Panopticus-Frame。它也会按内容选分支，差别在于一帧的所有视角共用同一分支。这样，读者可以区分“动态选择有用”和“选择细到每个视角有用”。基线也统一采用FP16 TensorRT及多视角批处理，软件加速本身没有只给完整方案。

原文的论证顺序有明确用途。§8.2先介绍基线与指标，§8.3开头说明在各设备上删掉超出内存限制的模块，再用基线推理耗时设定目标，带读者看图10的整条性能—时延曲线。后面单列跨场景实验，把目标固定为33 ms，在图11同时画综合检测得分（DS）与mAP。到§8.4才用距离、速度与昼夜变化解释困难；§8.5继续核对支撑调度的预测器和跟踪分支。读者依次知道“有没有收益”“在哪些条件有收益”“哪项内部设计支持收益”。

这里最容易抄错的是数字的主语。§8.3第11页中，62%和38%对应DS相对两种基线的平均提升；mAP对应36%和18%。摘要将62%概括为accuracy，改稿时应回到实验里的指标定义。DS使用mAP和位置、速度误差组合，不能把其提升写成mAP增加62个百分点。

下面差例与改稿均由助手自拟，不是论文原句或用户稿。

**待改段落**

> Panopticus improves accuracy by 62% because its scheduler is better. All methods use the same latency, and Figure 11 demonstrates that spatial adaptation is effective in every environment.

**诊断。** accuracy没有指定DS还是mAP；相同目标没有被写清；将整个系统收益全归给调度器；没有利用Panopticus-Frame说明选择粒度。

**完整英文改稿**

> To examine the benefit of selecting a branch for each camera view, we compare Panopticus with both BEVDet-R34 and Panopticus-Frame on AGX Orin under a 33 ms latency target. Panopticus-Frame adapts its branch once per frame, whereas Panopticus can assign different branches to the views within that frame. Figure 11 reports both the composite detection score and mAP across four scene categories. Across the evaluated scenes, the authors report an average detection-score improvement of 62% over BEVDet-R34 and 38% over Panopticus-Frame; the corresponding mAP gains are 36% and 18%. The comparison with Panopticus-Frame supports allocating computation at the view level, where spatial complexity can vary within a single frame.

改法的重点是先让对照承担一个具体问题，再给数字，最后把结论落回“视角粒度”。同样的方法可用于组网稿：保留也会适应的强基线，只改变适应发生在每批、每节点还是每次传输，检查哪种粒度带来独立收益。

## 重点二：预测误差、决策质量与实际期限分别举证

选这一维度，因为系统靠预测作选择。图15a给DS预测误差CDF，图15b给实际期限达成比例，图15c分设备呈现时延预测误差。三者连起来才知道模型误差怎样影响运行。

第12页§8.5报告90分位DS预测误差低于0.06，随后解释选择依据是视角间的相对得分差。这里还需要核对候选分支间的差距。助手构造一个最小算例：两个在相同资源限制下均可行的分支，真实得分为0.50与0.48，预测为0.48与0.50；两个误差都只有0.02，排序已经颠倒。这个算例只检验“误差小是否推出选择无损”的逻辑，没有复现论文调度，也没有证明论文实际频繁选错。

因此，在自己的实验里，除了报告误差，还应报告选中分支与真实最优可行分支之间的得分差，或者直接比较真实信息调度与预测信息调度。需要使用相同候选集、相同资源限制，才知道剩余损失来自预测还是候选能力。

**待改段落，助手自拟**

> The predictor has a small error, so it selects the optimal configuration and guarantees real-time execution.

**完整英文改稿，基于原文已有结果**

> We evaluate score prediction and deadline compliance separately. Figure 15a shows that the 90th-percentile detection-score prediction error is below 0.06. Figure 15b measures the resulting execution behavior: the system meets the device-specific latency targets in 94% of frames on average across the three devices. The latency-error distributions in Figure 15c further identify Xavier as the device with greater timing variation, which the authors associate with its tracker-update processing time. These measurements characterize prediction accuracy and observed deadline compliance under the evaluated workload.

这段完整保留了原文的可核对结果，结论落在测得的对象上。若要进一步写“预测几乎不损失最终性能”，应先完成上一段的决策损失对照。

## 图文搭配练习

实看第10页，图10跨两栏排列三台设备，颜色和点形一致；横轴范围随设备变化，纵轴得分范围一致。图11在右栏并列DS与mAP，让同一组方法的两个指标可以直接对应。实看第12页，图15a–d把预测误差、期限比例、时延误差和消融分成小面板；15d采用左右双轴，写正文时必须点明指标。双栏属于会议版式，选面板、坐标、分组与引用顺序属于作者的信息设计。

以下为助手原创的引图句—图注—解释句，可用于类似的调度预测实验，字母沿用图15便于核对。

> **Lead-in:** Figure 15 evaluates whether the predictor is accurate and whether its scheduling decisions meet the execution target.
>
> **Caption:** Predictor and scheduling behavior. Panel (a) shows the distribution of detection-score prediction errors; (b) reports deadline compliance for each device; (c) shows latency prediction errors; and (d) compares detection score and compliance with and without the tracker branch.
>
> **Interpretation:** The prediction-error plots describe the inputs to scheduling, while deadline compliance records the outcome of executing the selected branches. The tracker ablation then tests how a low-cost fallback changes that outcome.

若迁移到电芯组网，可画“预计批完成时间误差”“实际100 ms内收齐比例”“失败批的缺失条数”，分别连接预测、执行与任务损失。原项目的四板复用300条时槽结果仍按2026-11-05归档范围使用，不能写成300个实体节点验证。

## 可复用案例

| 维度 | 适用章节 | 触发问题 | 具体改法 | 来源 | 边界 |
| --- | --- | --- | --- | --- | --- |
| 实验设计、指标定义 | 基线与主结果 | 用固定配置基线把所有收益归给自适应，或把综合得分写成准确率百分点 | 加入已有适应能力但粒度不同的基线；逐个命名DS和mAP，再由对照归因到选择粒度 | Panopticus，§8.2–8.3、图10–11，第10–11页 | 33 ms为目标；实际期限达成另测；复合得分增幅不替代各分量 |
| 研究判断、图文搭配 | 预测器实验、系统时延 | 小预测误差被写成最优决策或期限保证 | 分别报告数值误差、所选方案损失和实际期限比例；用误差相对候选差距解释排序 | Panopticus，§8.5、图15，第12页；本文原创排序反例 | 排序反例只检验逻辑；原文没有给出本练习要求的完整决策损失对照 |

返回[每日索引](README.md)。
