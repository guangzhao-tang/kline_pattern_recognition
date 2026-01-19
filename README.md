# Stock Box Pattern Generator & Analyzer

本项目旨在生成和分析股票箱体震荡形态的K线数据。通过模拟生成大量符合特定箱体特征的K线数据，并提供人工筛选和清洗工具，构建高质量的箱体形态数据集，用于训练或策略回测。

## 📁 项目结构

```
day_to_scv/
├── generate_box_kline.py    # 核心脚本：生成箱体K线数据 (CSV + 图片)
├── clean_dataset.py         # 辅助脚本：根据图片筛选结果清洗 CSV 数据
├── plot_kline.py            # 工具模块：K线绘图逻辑
├── download_qfq_data.py     # 工具脚本：下载前复权股票数据 (可选)
├── data/
│   ├── generate_data/       # 生成数据的输出目录
│   │   └── box/
│   │       └── batch_YYYYMMDD_HHMMSS/  # 每次运行生成的批次文件夹
│   │           ├── csv/     # 存放生成的 .csv 数据文件
│   │           └── images/  # 存放生成的 .png K线图 (带序号)
│   ├── stock_data/          # 原始股票数据
│   └── kline_charts/        # 原始股票K线图
└── README.md                # 项目说明文档
```

## 🛠 环境依赖

本项目基于 Python 3 开发，需要安装以下第三方库：

*   **pandas**: 数据处理
*   **numpy**: 数值计算与随机模拟
*   **matplotlib**: K线绘图

安装命令：

```bash
pip install pandas numpy matplotlib
```

---

## 🚀 使用指南

### 1. 生成数据 (`generate_box_kline.py`)

用于批量生成符合“箱体震荡”形态的模拟K线数据。

*   **功能**：
    *   并行生成指定数量（默认100组）的K线数据。
    *   自动进行形态校验（如箱体上下沿接触次数、高低点时间间隔 > 10天等）。
    *   输出包含 `.csv` 数据文件和 `.png` 可视化图片。
    *   文件名带有 4 位序号前缀（如 `0001_box_...`），方便排序查看。

*   **运行方式**：
    ```bash
    python generate_box_kline.py
    ```

*   **配置参数** (在脚本 `__main__` 部分修改)：
    *   `AMPLITUDE_RANGE`: 振幅范围 (默认 10% - 30%)
    *   `DURATION_RANGE`: K线长度范围 (默认 50 - 150 天)
    *   `GENERATE_COUNT`: 生成数量
    *   `MAX_ATTEMPTS`: 最大尝试次数

### 2. 人工筛选与清洗 (`clean_dataset.py`)

在生成数据后，建议进行人工筛选以确保数据质量。此脚本实现了“看图删图，一键同步”的高效流程。

*   **操作流程**：
    1.  打开生成的 `data/generate_data/box/batch_xxx/images` 文件夹。
    2.  使用图片查看器浏览，直接**删除**不符合预期的 K 线图图片。
    3.  运行清洗脚本。

*   **运行方式**：
    ```bash
    python clean_dataset.py
    ```

*   **效果**：
    脚本会自动检测最新的批次文件夹，识别哪些图片已被删除，并同步删除对应的 `.csv` 文件，确保数据集的图片与数据一一对应。

### 3. K线绘图 (`plot_kline.py`)

这是一个通用绘图模块，通常被其他脚本调用，也可以单独使用。

*   **功能**：
    *   绘制标准的红涨绿跌K线图。
    *   支持显示箱体上下沿（黄色实线）。
    *   自动过滤非交易日或无效数据。

*   **主要函数**：
    ```python
    plot_candlestick(data, output_path, title="...", show_box_bounds=True)
    ```

## 📊 数据集结构

生成的 CSV 文件包含以下字段：

| 字段名 | 说明 |
| :--- | :--- |
| **Date** | 交易日期 (模拟生成的连续日期) |
| **Open** | 开盘价 |
| **High** | 最高价 |
| **Low** | 最低价 |
| **Close** | 收盘价 |
| **BoxHigh** | 箱体上沿价格 (理论值) |
| **BoxLow** | 箱体下沿价格 (理论值) |

---

## 📝 开发日志

*   **2026-01-19**:
    *   实现了 `generate_box_kline.py` 的多进程并行生成。
    *   添加了文件名序号前缀功能，解决排序问题。
    *   优化了箱体形态校验逻辑（高低点间隔 > 10天）。
    *   发布了 `clean_dataset.py` 实现数据清洗自动化。
