# 2026-12-02：三项候选的可复算检查

这些脚本仅使用公开方法启发的原创合成数据。没有设备测量、用户私有包记录、原论文代码或论文图像。结果用于判断当前构造是否值得继续验证，不能替代系统实验或完整查新。

在本目录执行：

```text
python feedback_cost.py
python sensing_code_audit.py
python sequence_cost.py
```

前后两个只需Python标准库；感知脚本另需NumPy。每次执行会重生成同目录对应JSON。

| 文件 | 固定条件和计数对象 | 本次结果及解释范围 |
| --- | --- | --- |
| [feedback_cost.py](feedback_cost.py) / [JSON](feedback_cost.json) | K=32，7接收端，公共头12字节；枚举欠1、2、4个原包的状态；两份固定随机菜单 | 四候选投影2字节，含种子公告整轮114字节；位图112、MDS91。仅计算控制消息，MDS与原块位图各有明确状态前提。 |
| [sensing_code_audit.py](sensing_code_audit.py) / [JSON](sensing_code_audit_results.json) | 同4相位档位、4观测、等能量；未知恒速多普勒与复幅度 | 全排列中16/24可辨；通用筛选复得原重排。混合路径反例残差4.29e-16；实际几何可实现性尚未核验。 |
| [sequence_cost.py](sequence_cost.py) / [JSON](sequence_cost.json) | 同7个RREF初态及64组固定种子合成状态；无丢包修复后缀；给各方法同样完整状态 | 原两首包均5帧，接收加源端工作61与65；完整插入峰值同5。候选搜索成本单列，未换算MCU时间。 |

主助手已再次执行三个脚本，断言通过，关键输出与笔记逐项对应。`sequence_cost.json`保留全部64组初态及结果，便于检查结论是否由某个初态支配。这些状态不代表真实网络的发生频率。

[当日研读及候选判断](../../2026-12-02.md)
