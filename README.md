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
- Excel 导入会先识别文件头：`.xlsx/.xlsm` 使用 `openpyxl`，旧版 `.xls` 使用 `xlrd`，避免把 BIFF/OLE 文件误当成 zip 格式。
- 文件导入、表头读取、列识别和数据源构建在后台线程执行，大 Excel / CSV 导入时主界面不应冻结。
- Excel / CSV 导入进度第一版使用不确定进度提示；取消导入为尽力取消，pandas 正在读取文件时可能无法立即中断。
- 表头读取、列类型识别和数据源缓存。
- 选择一个 X 列和多个 Y 列后绘制多条曲线。
- PyQtGraph 绘图、图例、网格、鼠标滚轮缩放、拖动平移和一键恢复全图。
- X 轴支持原始值、绝对时间、相对时间（秒 / 分钟 / 小时 / 天）。
- 时间列支持日期字符串、Excel 日期序列号、datetime 单元格和常见 epoch 秒 / 毫秒 / 微秒 / 纳秒输入。
- 绝对时间模式使用可读日期时间坐标轴，内部转换为 epoch seconds，不直接使用 datetime64 底层整数绘图。
- 相对时间模式以第一个有效时间为 0，并按所选单位显示。
- 主窗口 Toolbar 提供显示网格 / 显示图例 / 显示点标记高频开关。
- 主窗口 Toolbar 提供 `绘图视图设置` 入口。
- 绘图视图设置修改后可立即刷新当前已绘制曲线，尽量保留当前缩放范围。
- 绘图前的 X 轴转换、Y 数据清洗、空值处理、抽稀和点数统计在后台线程执行，主线程只负责更新 PyQtGraph 图元。
- 绘图视图设置窗口包含“绘图区”“数据绘制”“图例与渲染”三类设置。
- 绘图区设置支持背景模式、图标题、X/Y 轴标题和网格强度。
- 数据绘制设置支持绘制方式、默认线宽、默认点大小、最大显示点数、抽稀算法、空值处理和曲线名称格式。
- 图例与渲染设置支持抗锯齿、图例位置、图例字号和颜色方案。
- 时间缺口设置支持开关、最小缺口倍数、最小缺口时长和最大显示缺口数量。
- 曲线显示 / 隐藏。
- 基础曲线样式配置，包括线宽、曲线名称和颜色。
- 图例条目随曲线显示 / 隐藏同步刷新。
- 导出当前图为 PNG。
- 分层清空：当前图、当前文件、全部数据。
- 大数据绘图前通过 `downsample_min_max` 做 min/max 抽稀。
- 显示抽稀仅作用于绘图显示层；后台绘图准备会按当前可见 X 范围和绘图区像素宽度做自适应分箱，保留首尾、极值和原始 X 缺口边界点，并在检测到原始 X 缺口时用显示层 NaN 断开折线。
- 抽稀算法支持无抽稀、等间隔抽稀、Min-Max 包络抽稀和 LTTB 趋势抽稀；默认使用 Min-Max。
- 平移 / 缩放只移动已有图元，不自动触发后台重抽稀，避免 Toolbar 和坐标轴频繁重建；修改数据点显示相关设置或手动重新绘图时才重新抽稀。
- 原始 X 缺口可用半透明区域标识；该标识只属于显示层，PNG 导出可见，但不会写入 CSV / Excel 导出数据。
- gap overlay 默认最多显示 50 个明显缺口，避免大量半透明区域拖慢绘图。
- 多文件导入和单文件查看模式；合并对比图模式仅预留结构。
- 最小核心测试和 GUI smoke test。

## 文本与编码约定

- 程序内部配置、枚举和状态值使用稳定英文 / ASCII key。
- UI 中文文本只作为显示 label，不作为内部逻辑值或后续配置保存值。
- ComboBox 统一使用 `addItem(label, key)`，读取配置值时使用 `currentData()`。
- 旧中文 label 或旧英文 label 只通过 `curve_viewer.core.plot_enums` 的 normalize 函数兼容读取，不作为新配置值写入。
- 程序选项的中文显示文本集中在 `curve_viewer.ui.texts`，映射方向为稳定 key 到 UI label。
- 用户导入数据原样保留，包括中文列名、中文文本列、混合语言列名、用户曲线名、文件名和 sheet 名。
- CSV 读取按 `utf-8-sig` / `utf-8` / `gb18030` / `gbk` 顺序尝试，不使用静默丢字符策略。
- 后续如增加 CSV 导出，默认编码使用 `utf-8-sig`。
- 测试不依赖终端中文显示；legacy 中文 alias 测试使用 Unicode escape 表达。

## 设置文件

- 本项目使用项目根目录下的 `app_settings.ini` 保存应用级本地设置。
- 当前保存内容包括绘图视图设置、窗口尺寸、窗口最大化状态、最近导入目录和最近导出目录。
- 当前还保存 CSV 导入编码顺序和后续日志配置预留字段。
- `app_settings.ini` 不保存 DataFrame、原始数据点、曲线 payload、导入文件内容或 PNG 内容。
- 配置文件中程序选项保存稳定英文 key，不保存中文 label。
- `app_settings.ini` 属于本地用户配置，已加入 `.gitignore`，不建议提交到 Git。
- 字段、默认值、schema version 和合法 key 详见 [docs/settings_ini.md](docs/settings_ini.md)。


## 曲线图浏览器

- 主窗口中间绘图区支持浏览器式多图页，每个图页对应一个独立曲线图。
- 每个图页独立保存当前数据源引用、X/Y 列选择、绘图视图设置、曲线配置、显示/隐藏状态和缩放视图状态。
- 原始 DataSource 仍由全局 session 统一管理，多个图页只保存 `source_id`，不会复制 DataFrame 或原始数据点。
- 关闭图页只删除该图页配置和图元，不删除已导入数据源。
- PNG 导出、绘图设置、曲线显示/隐藏和样式修改均作用于当前激活图页。
- 当前图页支持 X 轴区间选择，并可基于所选区间生成新的曲线图页。
- 区间新图页继承原图页的 X/Y 列、曲线样式和绘图设置，仍只引用原始数据源，不复制 DataFrame。
- 区间筛选基于原始 DataFrame 的 X 列转换结果完成，不使用抽稀后的显示点。
- 后续 CSV / Excel 区间导出、多文件对比会基于该多图页框架继续扩展。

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
## 当前图页数据导出

- 支持导出当前激活图页的数据到 CSV 或 Excel `.xlsx`。
- 如果当前图页存在 X 区间筛选，导出该区间内的数据；如果没有区间筛选，用户确认后可导出当前图页全部曲线数据。
- 导出数据基于原始 DataFrame 按当前图页配置重新筛选，不使用抽稀后的显示点。
- 默认导出当前可见曲线涉及的列，重复 Y 列只导出一次。
- 导出列包含原始 X 列、图上使用的 `_plot_x` 列和当前可见 Y 列。
- CSV 导出使用 `utf-8-sig`，便于 Windows Excel 正确识别中文列名。
- Excel 导出使用 `.xlsx`，超过单 sheet 行数限制时提示改用 CSV。
## Left / Right Y Axis

- Each curve can be assigned to the left Y axis or the right Y axis.
- Curves use the left axis by default; the current implementation supports one right axis.
- The curve configuration table order is: Visible | Curve name | X column | Y column | Y axis | Line width | Color | File.
- The File column is placed last and keeps the full file name in the tooltip.
- Right-click the Y column or Y axis cell to choose left or right axis.
- Axis configuration is stored with stable internal keys: `left` and `right`.

## Folder Browser Import

- The toolbar provides a folder selection entry for browsing supported data files.
- Folder selection indexes supported files only and does not load all CSV / Excel data into memory.
- Supported extensions are `.csv`, `.xlsx`, `.xlsm`, and `.xls`; temporary Excel files such as `~$sample.xlsx` are skipped.
- The file list shows file name, type, size, and load state.
- Selecting a file reads header and column metadata in a background thread.
- Clicking Plot loads the selected file on demand if full data has not been loaded yet, then continues plotting automatically.
- CSV folder loads continue to use the configured encoding order from `app_settings.ini`.
- Optional automatic header pre-read is represented by the `folder.auto_read_headers` setting; the default behavior is on-demand loading.

## View State Architecture

- Each plot tab stores lightweight tab state in `PlotViewState`.
- `PlotViewState` keeps source references, selected X/Y columns, display options, curve configs, X range state, view range, and the latest render request id.
- It does not store DataFrame objects, downsampled arrays, QWidget instances, or pyqtgraph items.
- `PlotTabPage` now primarily hosts a `PlotWidget` plus its `PlotViewState`.
- Plot prepare requests are built from `PlotViewState`, reducing scattered state mutation before rendering.
