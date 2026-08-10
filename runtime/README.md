# Runtime

这里保存运行时内容，不保存产品规则。

- `runs/`：当前正式运行。
- `history/runs/`：开发尝试和旧运行，只用于回溯。
- `history/weeks/`：跨周趋势使用的冻结历史。
- `history/research/`：PDF、DOCX 等需求研究过程文件。
- `dependencies/`：本地 Python 及附加包。
- `cache/`：可重新生成的缓存。
- `tmp/`：临时解包、测试和审阅文件。

任何运行都必须有 `run-config.json` 和 `run-manifest.json`。

