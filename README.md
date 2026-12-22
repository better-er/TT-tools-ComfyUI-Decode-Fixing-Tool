# TT-tools-ComfyUI Decode Fixing Tool 🔧

一个功能强大的PNG图片处理工具，支持TT-tools加密v1解码。

## 背景

TT-Tools仓库提供的exe工具**完全无法正常解码**PNG图片中的LSB隐写内容，存在严重的功能缺陷。其工具的性能也极其糟糕，处理速度令人难以忍受，然后再告诉你处理失败。被迫用纯Python从零开始重写了完整的LSB隐写提取和反色处理逻辑，实现了其仓库工具应该有但一直没有的功能，并进行了狠狠的性能优化。

## 功能

### 1. **TT-Tools加密v1解码** (LSB隐写提取)
- 支持从PNG/JPG图片的最低有效位(LSB)中提取隐藏文件
- 自动识别常见文件格式(PNG、JPG)
- 支持灰度图/RGB/RGBA多种色彩模式
- 使用numpy向量化操作，高效提取二进制数据

### 2. **反色处理**
- 对图片进行255反色处理（255 - 像素值）
- 保留Alpha通道（RGBA、LA、PA模式）
- 支持调色板模式(Palette)自动转换
- 支持所有RGB模式图片

### 3. **智能处理流程**
- 优先尝试LSB解码（TT-Tools加密v1）
- 解码失败自动回落为反色处理
- 保留原始PNG元信息，保留直接在ComfyUI以图片打开工作流的能力
- 实时监控源文件夹，自动处理新增图片

## 项目结构

```
png_reverse/
├── reverse_with_info.py       # 主程序：PNG处理和监控
├── lsb_extractor.py           # LSB隐写提取模块
├── source_png/                # 源图片目录（自动创建）
├── processed_png/             # 处理结果目录（自动创建）
├── used_png/                  # 已处理文件存档（自动创建）
└── README.md                  # 本文件
```

## 使用方式

```powershell
uv run reverse_with_info.py
```
或自行管理环境后用python运行

程序会：
1. 监控 `./source_png/` 目录
2. 发现新的PNG文件时自动处理
3. 将结果保存到 `./processed_png/`
4. 将原文件移到 `./used_png/`

## 许可

本项目采用 [MITNC-1.0](./LICENSE)，允许修改、分发和商用。授权范围不包括 Anthropic 及第 2 条列明的其他主体。
