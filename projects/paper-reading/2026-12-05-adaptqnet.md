# AdaptQNet：怎样用实测成本支持搜索，并如实解释性能取舍

论文：Yansong Sun, Jialuo He, Dirk Kutscher, Huangxun Chen，*AdaptQNet: Optimizing Quantized DNN on Microcontrollers via Adaptive Heterogeneous Processing Unit Utilization*，MobiCom 2025。[DOI](https://doi.org/10.1145/3680207.3765247) · [作者全文](https://www.chenhuangxun.com/files/mobicom25-adaptqnet.pdf) · [会议录用目录](https://www.sigmobile.org/mobicom/2025/accepted.html)。

本次按 DOI 和规范标题检查，历史索引未命中。实际阅读作者19页版本的正文 pp.1–13、附录 pp.16–19；pp.14–15参考文献用于查找来源，未逐条追读。查看了 PDF pp.4、10、11 的渲染页。附录包含作者的运行说明，本次未运行训练、部署或作者实验。

## 六项内容卡片

| 项目 | 本文内容与位置 |
| --- | --- |
| 问题 | 怎样让受内存限制的 MCU 执行精度合适的神经网络。§1、§3.1 |
| 缺口 | 搜索只考虑整数精度时，会漏掉已有 FPU 能支持的配置；双核还带来额外执行选择。§2.2 |
| 观察 | 层间精度需求不同，核间传输和转换也进入执行成本。表3、图3 |
| 方法 | 先搜索单分支精度，再为选定层加入双分支；预先删除超过 RAM 条件的分支，用时延模型指导搜索。§3 |
| 证据 | 图8检查算子模型与组合后时延，表4比较整体结果，表5比较两阶段结果。§5 |
| 边界 | 硬件与算子支持决定可用空间；本文的双核结果呈现不同的精度、时延取舍。§4、表5、§7 |

选择两项重点：**实验段落怎样逐步建立成本模型的可信度**，以及**表格有相反方向的变化时，正文怎样准确说明收益**。这两点可以直接用于组网论文的完整时延核算、模块开销及消融结果写作。

## 重点一：把“为什么可信”安排成下一项实验

§3.2先说明搜索需要什么成本，§4交代执行环境和测量方式，§5.1再逐步检查预测依据。图8(b)按算子检查计算规模与时延；图8(c)把多个算子组合，检查单项模型能否解释完整执行；图9(b)加入双核之间的数据传递。读者沿着“部件能预测吗—组合以后仍有效吗—协同增加了什么成本”前进。

这个安排可用于电芯 UWB 组网的时延段落：先给一次收包的时间定义，再检查多包连续接收能否按单包叠加，最后加入广播、处理和补发。无线协议存在排队、重叠和重试分支，完整时延模型需要保留这些过程，不能直接照搬算子求和。

以下均为助手原创训练句，差例不是原论文或用户稿件原句。

**自拟差例：**

> We measure several delays and obtain an accurate model. Figure X shows the results. We then use the model to find a good network configuration.

**诊断：** “accurate”缺少检验对象；读者不知道测量支持哪个预测，也不知道单包测量怎样进入一轮采集。

**英文改稿，作为待实验段落的设计稿：**

> The scheduler requires the time needed to complete a collection round, including recovery from missing packets. We therefore measure reception, processing, and feedback costs separately, then replay complete schedules to test whether these components predict the observed completion time. Figure X compares predicted and measured times for schedules excluded from fitting. We examine the residuals by retry count to determine whether recovery introduces a cost that the component model misses. This check establishes which operating conditions the scheduler can evaluate before its selected configurations are tested on the network.

第一句承接调度器的需求；第二句交代由部件到整轮的验证；第三句规定图上比较对象；第四句把误差接到重试机制；末句说明验证结果怎样约束下一步。这个练习安排了检验任务，没有填写尚未取得的测量结果。

**图文练习。** 原创方案用两幅图：左图为整轮预测值与实测值，画相等参考线；右图按补发次数显示预测残差，保留每组样本数及区间。横纵坐标均使用同一轮起止定义。引图句沿用上段 Figure X 句。图注草稿为：

> Predicted and measured collection times under held-out schedules. The left panel evaluates complete rounds against the equality line; the right panel groups prediction errors by retry count. Both panels include synchronization, reception, feedback, and recovery within the same round boundary.

解释句在取得结果后回答哪个条件产生偏差，并说明对调度选择的影响。图注说明读法，正文解释偏差原因；两者各承担一个任务。

## 重点二：把“模块有益”写成可核对的取舍

表5的 MobileNetV2 两阶段准确率为83.8%和84.2%，时延为102.39和109.11 ms；另两模型则在降低时延时降低了准确率。§5.3接续这一表格时，精度与效率的变化需要分别交代。仅用“保持精度”“更高效”容易掩盖读者关心的代价。

**自拟差例：**

> The second stage improves performance by exploiting the additional core.

**完整英文改稿，使用表5数据另写：**

> The second search stage changes the accuracy–latency trade-off. For MobileNetV2, accuracy rises from 83.8% to 84.2%, while latency increases from 102.39 to 109.11 ms. The other two models reduce latency at the cost of lower accuracy. These results support evaluating the selected configuration against the application's requirements rather than treating a second core as a uniform improvement.

这个段落把模块的作用限定为取得不同配置，避免把一个指标的改善归到所有指标。0.4是准确率百分点差；6.72 ms是时延差。论文这项对照没有给出重复搜索的置信区间，改稿不把微小差值扩展为统计显著结论。

迁移到组网写作时，先问完整目标是否改善：更短间隔可能伴随更多补发；第一次收包率下降也可能伴随整轮更快。报告首次收包、补发成本和截止时间内收齐率，并明确使用哪个指标选择配置。当前公开项目记录中的300条为虚拟排程记录，不能用这类写法改成300个实体节点结果。

**原创图文方案。** 为每个模型画从第一阶段到第二阶段的两个点，以时延为横轴、准确率为纵轴；使用相同模型标记，箭头只表示阶段变化。若应用有明确精度门槛，再画门槛线。引图句与图注分别为：

> To show what the second stage exchanges for each gain, Figure Y pairs the two configurations of each model.

> Accuracy and latency before and after the second search stage. Each pair refers to the same model and dataset; arrows indicate the change in selected configuration. A move toward lower latency can coincide with a reduction in accuracy.

图后解释只讨论数据支持的变化，不把箭头方向当成新因果证据。

## 实际页面观察与核查

- PDF p.4图3用体系结构、通信步骤和时序三个子图解释同一个执行过程，颜色与组件身份对应；时序中的等待和搬运保留在计算以外。双栏是模板背景，选择这三个子图及其对应关系是作者设计。
- PDF p.10图8(c)的相等参考线帮助读者判断预测误差；图9把超参数表、通信曲线和精度分布放在一起，承担的任务不同。改作组网报告时，可以把参数表移到设置部分，让每幅图围绕一个实验问题组织。
- PDF p.11表5的粗体主要突出较小的模型或时延。读正文仍须同时核对准确率列，不能用粗体代替“哪个方案满足当前目标”的判断。
- p.4式(1)下列出五档精度，却代入`(6+15)^52`；随后先导实验按五档、十五种单/双分支计算。训练笔记只采用明确的实验设定，不复用这一代入数字。
- p.3引言对 MobileNetV3-Small 报75.9%，表4/5报76.2%；本练习按表5的两阶段配对值。作者版本这些位置的差异未从代码进一步核验。

## 可检索改稿案例

| 编号 | 维度 | 适用章节 | 触发问题 | 具体改法 | 来源与边界 |
| --- | --- | --- | --- | --- | --- |
| AQ-01 | 实验衔接、可信度 | 成本建模、评估 | 单项测量后直接声称整轮模型可靠 | 依次验证部件、组合与新增协同开销；保留未参与拟合的完整任务检查 | AdaptQNet §3.2、§5.1，图8–9；网络中的重试与重叠另行建模 |
| AQ-02 | 结论强度、图文配合 | 消融、整体性能 | 只写“有提升”，省略变差的目标指标 | 同一条件成对报告收益与代价，用应用约束判断配置；不把粗体视作总体最优 | AdaptQNet §5.3、表5；无重复试验时不添显著性结论 |

表达候选 `at the cost of` 表示收益伴随明确代价，后接名词或动名词；原创例句：*The shorter guard interval reduces idle time at the cost of more retransmissions in this trace.* 只有两项变化和对应条件得到验证时，才把它写入结果段。该表达是本次改稿练习的选择，未作为论文原句引用。

返回[当天记录](2026-12-05.md)或[研读索引](README.md)。
