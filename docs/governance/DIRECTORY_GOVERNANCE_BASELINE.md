# 目录治理基线

记录时间：2026-07-30

## 治理前状态

- 唯一入口：`python workspace/scripts/weekly.py`
- 入口预检：通过
- 单元测试：8 项通过
- 当前正式运行：`workspace/runs/2026-W31-phase2-source-quality-v4`
- 当前正式交付：`output/2026-W31/2026-W31-phase2-source-quality-v4`
- 当前 VALIDATE 阶段：仍为产品开发阶段原有的 `blocked_phase_9`

## 冻结文件

| 文件 | SHA256 |
|---|---|
| `weekly_report.png` | `6FA871AEC5741C3B06A8191393BA28A1F936CFE8B698D05C945BA4D8E323CDCD` |
| `raw_news.json` | `077E5ADF3BAE244FDD84312123C1E51EA6E7F519617F81DA9BDD635CB53E5431` |
| `candidates.json` | `B85BC82E652A281FCDAF96EE83E50D7D65B0BBF0739F206D88B823272E404F9C` |
| `events.json` | `C80CFA4E4415FE8C970C9DAD19538FE43E743007FC0B26EE197792909A901CC1` |
| `analysis.json` | `14E6BCC18873EA6016FBB30DE7A5F9D39405215BE9C720BB441BC6E088749B96` |

治理完成后，上述内容哈希必须保持一致；允许路径改变，不允许内容被改写。

