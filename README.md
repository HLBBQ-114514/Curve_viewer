# Curve_viewer

Curve_viewer 是一个独立曲线绘图查看器，用于读取 CSV / Excel 数据、识别表头、选择 X 列和多个 Y 列，并使用 PyQtGraph 快速绘图、查看和导出。

本项目当前不接入试井拟合软件，不依赖 modern_welltest / icv_pwf / scenario1 / scenario3 等业务模块，不读取或写回任何工程参数。后续外部软件接入只通过 `curve_viewer.adapters.public_api` 提供的薄接口完成。

原始文件只读，程序不会修改源 CSV / Excel 文件。

## 环境创建

推荐使用 Python 虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

如果 PowerShell 阻止脚本执行，可在当前 PowerShell 会话中先运行：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

`environment.yml` 仅保留为 Conda 用户的可选参考。

## 启动

```powershell
python -m curve_viewer.main
```

## 当前已实现功能

- 独立 PyQt 主窗口，标题为 `Curve Viewer`。
- 顶部工具栏、左侧数据源列表、中间绘图区、右侧曲线配置区和底部状态栏。
- 导入 CSV 文件，按 `utf-8-sig` / `utf-8` / `gb18030` / `gbk` 顺序尝试。
- 导入 xlsx / xlsm / xls 文件，默认读取第一个 sheet，并预留 sheet 选择接口。
- 表头读取、列类型识别和数据源缓存。
- 选择一个 X 列和多个 Y 列后绘制多条曲线。
- PyQtGraph 绘图、图例、网格、鼠标滚轮缩放、拖动平移和一键恢复全图。
- 主窗口 Toolbar 提供显示网格 / 显示图例 / 显示点标记高频开关。
- 主窗口 Toolbar 提供 `绘图视图设置` 入口。
- 独立绘图视图设置窗口。
- 抗锯齿设置。
- 默认线宽和默认点大小设置。
- 曲线名称格式设置。
- 曲线显示 / 隐藏。
- 基础曲线样式配置，包括线宽、曲线名称和颜色。
- 图例条目随曲线显示 / 隐藏同步刷新。
- 导出当前图为 PNG。
- 分层清空：当前图、当前文件、全部数据。
- 大数据绘图前通过 `downsample_min_max` 做 min/max 抽稀。
- 多文件导入和单文件查看模式；合并对比图模式仅预留结构。
- 最小核心测试和 GUI smoke test。

## 文本与编码约定

- 程序内部配置、枚举和状态值使用稳定英文 / ASCII key。
- UI 中文文本只作为显示 label，不作为内部逻辑值或后续配置保存值。
- ComboBox 统一使用 `addItem(label, key)`，读取配置值时使用 `currentData()`。
- 旧中文 label 或旧英文 label 只通过 `curve_viewer.core.plot_enums` 的 normalize 函数兼容读取，不作为新配置值写入。
- 用户导入数据原样保留，包括中文列名、中文文本列、混合语言列名、用户曲线名、文件名和 sheet 名。
- CSV 读取按 `utf-8-sig` / `utf-8` / `gb18030` / `gbk` 顺序尝试，不使用静默丢字符策略。
- 后续如增加 CSV 导出，默认编码使用 `utf-8-sig`。

## 后续规划

- Excel 多 sheet 选择流程。
- 多文件曲线合并对比。
- 原始 X、绝对时间、相对时间对齐。
- 右轴绘图。
- X / Y 对数坐标。
- 外部 DataFrame / table 接入。
- 配置保存。
- exe 打包。

## 架构边界

内部数据链路限定为：

```text
file path -> file import -> header detect -> column detect -> data source cache -> curve config -> downsample -> plot display -> image export
```

禁止接入或复用试井软件链路：

```text
raw_data -> edit_data_model -> clean_data -> analysis_extract_data -> ModelRunResult
```

core 层不依赖 PyQt5 / pyqtgraph；UI 层通过 core 数据模型读取数据和曲线配置。
