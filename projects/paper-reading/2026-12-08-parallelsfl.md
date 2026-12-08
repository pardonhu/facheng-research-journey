# ParallelSFL：把中间开销接到同一任务的完成成本

## 来源与实际阅读范围

**ParallelSFL: A Novel Split Federated Learning Framework Tackling Heterogeneity Issues**，Yunming Liao、Yang Xu、Hongli Xu、Zhiwei Yao、Liusheng Huang、Chunming Qiao，ACM MobiCom 2024，pp.845–860，[DOI 10.1145/3636534.3690665](https://doi.org/10.1145/3636534.3690665)。[主会程序](https://www.sigmobile.org/mobicom/2024/program.html)将其列入 Advanced Machine Learning for Mobile Systems；本轮读的是带正式 DOI 的[16页作者稿](https://arxiv.org/pdf/2410.01256)。按 DOI 与规范标题检查，历史索引没有重复。

实际阅读正文 PDF pp.1–13，覆盖问题、相关工作、训练过程、公式、聚类算法、实验与结论。实际查看 pp.11–13 的渲染页面，重点核对 Fig.6–10。参考文献用于定位，没有逐篇补读；没有运行作者训练系统。

选择两个重点：**实验的衔接与结论层次**、**指标边界与图文解释**。论文把服务器通信瓶颈、节点等待、数据分布差异连到训练结果，适合练习如何在组网论文中区分“局部操作更省”与“完整任务更省”。其主要对象为边缘协作训练，可为无线组网中的任务分工和测量写法提供参照。

## 问题—缺口—观察—方法—证据—边界

| 项目 | 内容与位置 |
|---|---|
| 问题 | 单个边缘节点难以训练完整模型；把上层模型集中在参数服务器，又产生持续特征与梯度通信，pp.1–4。 |
| 缺口 | 算力、链路和数据分布的异质性共同影响分组；仅按快慢分组不能保证组内数据合适，pp.2–3。 |
| 观察 | 连续交换可留在组内，服务器周期接收整模；承担上层模型的节点也会成为新瓶颈，§3.3、§4.3。 |
| 方法 | 用带宽和计算约束限制组规模，以等待时间与标签分布差异决定分组，再安排各组更新次数，§4、Alg.1。 |
| 证据 | 80台Jetson的硬件实验同时报告准确率、到目标准确率的时间、通信量与等待；组件实验比较随机分组、固定更新和完整方案，§5.1–5.4。 |
| 边界 | 100–400节点的规模实验是仿真；节点增加也增加每轮样本。该实验没有固定总工作量，§5.5。状态监测成本在模型中被忽略，§4.2。 |

## 原文如何一步步写实验

### 1. 先建立能比较的终点

§5.1（p.9）先定义指标，再在§5.2比较结果。时间取达到共同可达准确率的实际经过时间；通信量计入服务器—节点及组内节点之间的传输。读者由此知道比较是在完成什么工作之后停止计数。

对组网论文可直接采用的写法是：在报“时延减少”之前，先说明一批请求何时发出、哪些结果算交付、失败请求如何计入。改变批次数、有效负载或成功门槛会改变任务本身，这些条件应在比较开始前固定。

### 2. 先交代最终表现，再解释内部原因

§5.2依次用Fig.4–5报告准确率随时间的变化，用Fig.6报告达到目标准确率的通信量，再用Fig.7解释等待时间。这个顺序让内部指标承担解释职责。

其中一个有用的细节是：作者承认AdaSFL的等待时间更低，ParallelSFL仍在完整训练结果上占优。这提醒改稿时保留中间指标的不同排序。不能把“最终更快”改写成“每个环节都更快”，也不能凭等待时间单项证明完整机制。

§5.2主要用顺序连接词串起实验。迁移时可以写出每个新实验要回答的疑问，例如：“The preceding result establishes the completion-time benefit. We next examine whether it comes from shorter waiting periods or from less communication.” 这是助手原创过渡句，需要相应分因实验支持。

### 3. 组件实验把解释变成对照

§5.4（p.13）先明确两个组件，再定义三个配置：随机分组且固定本地更新、设计分组但固定更新、设计分组并调整更新。Fig.9分别放IID与non-IID场景，观察训练速度及最终准确率的变化。

这是一条逐步添加组件的证据链。它能支持每次增加组件的条件收益；要判断两个组件是否相互促进，还需补齐“随机分组＋自适应更新”的第四配置。改稿时应将现有三配置能回答的问题写清楚，不将其提升为完整的交互效应证明。

### 4. 结论的力度要与数字对应

p.10的Speech例子给出2893秒与3267秒，二者之比约1.13；p.13结论的“至少1.36倍”不适合无条件迁移成全场景最低加速。这里只核对了这组正文数字，没有复算全部结果。用于自己的论文时，应给出范围覆盖哪些任务、哪组基线、哪种数据分布。

另有一处文字标注需核对：p.12的QNLI等待时间段落将AdaSampling、AdaSFL写在9.6秒、34.5秒之前；Fig.7d的颜色及相邻说明显示AdaSFL处于较低等待区间。本笔记不擅自给作者交换数值。迁移到改稿流程中的具体动作是：让每个结果数字对应图中明确的系列名。

## 图文与版面：实际看到了什么

PDF p.11上半页将Fig.6、Fig.7各排成四个数据集面板；同一数据集在两行保持同一列，读者可以上下对应任务。Fig.6的纵轴数量级不同，Speech标为千MB，其余为万MB，因此不能只看柱子高度跨数据集比较。Fig.6与Fig.7的配色也不同；迁移时宜让同一方法跨图保持颜色与标记，减少反复查图例。

p.12的Fig.9将IID与non-IID并排；Fig.10再将到达目标的时间和训练轨迹并排。p.13正文明确把规模结果称为仿真，Fig.10图注本身没有标明。自己的论文应在图注同步注明数据来源。

双栏正文、页眉和字号来自会议模板；面板对应方式、指标组合、图例、刻度和图注信息属于可学习的设计选择。

## 原创改稿练习：把局部节省与完整任务分开

以下场景、数字及英文均由助手为训练自拟，**不是论文原句、作者实测结果或用户稿件**。假设同一批传感记录、相同成功标准下，原方案直接转发，总通信量20 KiB均为数据转发，没有另行组内协调或组间汇总，完成时间8秒；新分组方案的数据转发为12 KiB，另有5 KiB组内协调和4 KiB组间汇总，完成时间9秒。这里仅做加法和比例解释，没有运行无线实验。

**自拟待改段落：**

> Our grouping method reduces traffic by 40% and therefore improves network efficiency. Figure X shows that the forwarding traffic is lower. The method also reduces unnecessary waiting and is suitable for large networks.

**诊断。** 40%只描述数据转发量的减少，段落却将其推广为总通信收益；“therefore”跳过了协调与汇总；等待没有数据；规模没有实验。段落既缺比较终点，也缺通往结论的依据。

**完整英文改稿：**

> We evaluate whether grouping reduces the cost of delivering the same batch of sensor records. Both configurations use the same payloads and completion criterion. Figure X separates data forwarding, intra-group coordination, and inter-group aggregation. Grouping reduces forwarding traffic to 12 KiB, but coordination and aggregation add 9 KiB, bringing its total to 21 KiB compared with 20 KiB for the baseline. Completion time also increases from 8 to 9 seconds. In this illustrative case, the forwarding reduction is insufficient to offset the additional group-management cost. The next experiment should hold the payloads and delivery criterion fixed while varying group size to identify when this overhead can be amortized.

**改法理由。** 首句提出可检验问题，第二句固定任务；第三句规定读图方式；随后将局部量加回总量，再给完整任务结果；末句由暴露出的成本产生下一轮实验。下一轮沿用原参数和测量方法，只改变组规模，并保留原方案对照。

这里的写作insight是：**把优化移到一个新层级后，应追问新层级替谁承担了工作，以及这份工作计入了谁的账。** 同样适用于把处理搬到网关、把反馈合并到控制帧或让邻居代测的组网设计。

## 原创引图句—图注—解释句

计划为上面的自拟练习画三个面板：左侧堆叠总字节并标明三项组成，中间为同批交付时间，右侧为各配置满足成功标准的记录数。统一方案颜色，字节从0起始。右侧用于检查节省是否来自少交付；当前假设只规定二者满足相同标准，没有填入未测记录数。

**Lead-in:** “To determine whether the forwarding reduction survives the complete delivery process, we account for all three communication stages in Figure X.”

**Caption:** “Illustrative accounting for the same sensor-record batch. Panel (a) includes forwarding, coordination, and aggregation bytes; panel (b) measures time until the shared completion criterion is met. Panel (c) is reserved for delivered-record counts in the planned experiment. The values in panels (a) and (b) are constructed for this writing exercise.”

**Explanation:** “The grouped configuration saves forwarding bytes, while its additional coordination and aggregation traffic increases the total by 1 KiB. The longer completion time motivates a group-size experiment under the same workload.”

## 可检索的两条改稿案例

| 维度 | 适用章节 | 触发问题 | 具体改法 | 来源 | 边界 |
|---|---|---|---|---|---|
| 指标定义、实验衔接 | Evaluation、端到端任务成本 | 局部字节或等待减少被直接写成总收益 | 先固定共同完成标准，计入所有参与链路，再用内部量解释总时间与总通信量 | ParallelSFL §5.1–5.2，PDF pp.9–12，Fig.4–7 | 原文忽略监测成本；在新系统中需要重新计量，不能沿用“可忽略”假设 |
| 可信度、图文搭配 | Ablation、Scalability | 顺序添加组件被写成完整归因，仿真被混入实测 | 列清每个配置保留的组件；在图注同步注明仿真与工作量变化；交互结论需补第四配置 | ParallelSFL §5.4–5.5，PDF pp.12–13，Fig.9–10 | 80台硬件与100–400节点仿真分开；更多节点同时更多样本不是固定工作量扩展 |

后续使用这些案例时，先核对当前论文的任务、证据和作者意图，再修改过渡、计量范围和结论。该练习尚未迁移到用户稿件。
