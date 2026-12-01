# 先读直接近邻：广播更少，不一定更早完成

本次为研究候选查新补读经典工作，按问题追溯年份。以下记录支持候选筛查，不计入近三年新论文数。

## Splash 已经解决了什么

**Splash: Fast Data Dissemination with Constructive Interference in Wireless Sensor Networks**，NSDI 2013，pp.269–282。[作者全文](https://www.comp.nus.edu.sg/~chanmc/papers/splash_nsdi13.pdf)。实际阅读全文14页，重点核对§3–5；查看PDF第12页的图5与表6。

| 问题 | 原文实际方法及位置 | 对本次查新的影响 |
| --- | --- | --- |
| 不同接收者缺不同包 | §4.4，第275页：先广播两遍，再发随机XOR组合，最后局部恢复 | “混合别人各自缺的包”已有实现 |
| 编码包头太大 | §4.4：用包序号作种子重建参与XOR的原包 | “用已知编号省系数字段”已有实现 |
| 解码成本抵消节省的传输 | §4.4明确因计算成本放弃更复杂的逐轮编码 | 前人已考虑计算成本；新研究须比较具体处理机制 |
| 接收、转发、存储冲突 | §4.6，第276页：将部分SPI准备移到接收期间，转发期间写Flash | “把计算或搬运塞进通信空隙”已有实现 |
| 应用与分发同时运行 | §5.1，第277–278页：前三轮关闭SFD以外的中断；32 KB实验暂停应用约8.2秒 | 其快速分发条件不满足持续周期采集；需要保留这个资源差别 |

这里的剩余问题应写成：在采集截止期持续生效时，编码选择能否改变接收端下一段必须完成的工作，并因此更早完成整份数据交付。仅缩短编码代码、增加缓存、安排普通抢占，都要先作为强基线。

## 从表6学到的实验写法

§5.2先问旁听是否减少局部恢复成本，再列有无旁听对照。表6第五组有旁听时，待恢复包更多（1356对1131），完成时间却更短（22.68对26.75秒）；正文接着检查整份数据已齐的节点比例（90.58%对83.33%）。这个例外迫使解释从“包少了”推进到“谁还没完成”。

读图时要保持统计单位：待恢复包数、已完成节点比例和全网完成时间回答三个问题。表中平均值无法替代逐组比较；第五组也不足以单独证明全部时间差都由完成节点比例造成。

下面是助手依据表6另写的英文训练段落；差例和改稿均非论文原句，也非用户稿。

> **自拟差例：** Overhearing reduced the number of missing packets and therefore accelerated dissemination in every experiment.

诊断：第五组与第一项判断冲突；整网完成时间还受缺包集中在哪些节点影响。

> **原创改稿：** We examine whether overhearing reduces the work left for local recovery. In the fifth tree, overhearing increased the number of packets requiring recovery from 1,131 to 1,356, while reducing completion time from 26.75 to 22.68 seconds. The fraction of nodes holding the complete object also increased from 83.33% to 90.58%. This comparison shows why the number of missing packets alone is insufficient to explain completion time: the distribution of those packets across unfinished nodes also matters.

修改时先交代比较任务，再保留会改变解释的例外，随后引入第二个指标。最后一句落在指标解释力上，没有补造单因素因果证据。

## Pando 的阅读范围与已知机制

**When Pipelines Meet Fountain: Fast Data Dissemination in Wireless Sensor Networks**，SenSys 2015，DOI [10.1145/2809695.2809721](https://doi.org/10.1145/2809695.2809721)。出版信息由[作者机构记录](https://repository.hkust.edu.hk/ir/Record/1783.1-131963)核对。作者旧PDF当前无法完整访问；本次只取得原PDF第4–5页§3、§3.2的索引正文片段，未声称全文精读或视觉检查。

这些片段已明确说明：把编码/解码放入确定长度的CPU空闲区间，同时保持无线转发同步；数据分发期间暂停一般网络活动。因此，单独提出“计算与收发重叠”不能作为新机制。需要继续核对的对象是不同接收端、不同消元状态与硬截止期共同存在时，发送内容如何改变后续可执行动作。

## 可查用的写作案例

| 维度 | 适用章节 | 触发问题 | 具体改法 | 来源 | 边界 |
| --- | --- | --- | --- | --- | --- |
| 指标与结果解释 | Evaluation | 用补发帧数直接解释整网完成时间 | 同列未完成节点、局部恢复工作和整网完成时刻，再解释例外 | Splash §5.2表6，PDF第12页 | 需要逐组对照；不从一个例外推出唯一因果 |
| 公平性与可信度 | Related Work / Evaluation | 将暂停业务的分发结果和持续业务方案直接比较 | 列出应用是否暂停、中断是否可用、计时终点，再决定比较指标 | Splash §5.1，PDF第9–10页 | 资源条件差异不自动构成新贡献 |
