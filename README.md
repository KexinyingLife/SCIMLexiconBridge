# SCIMLexiconBridge

> macOS 简体拼音输入法词库优化软件

把第三方输入法词库导入到 macOS 自带简体拼音的一个桥接工具。

## 为什么会有这个项目

此前一直在使用macOS自带拼音输入法，但是由于词库问题，导致这个输入法非常难用，但换其他输入法外观接受不了，尤其是候选词数量不能随着长度的变换这一块令人恼火，而macOS自带的“文本替换”不支持大规模的拼音数量，会导致系统卡顿，于是我打算从源文件下手，找到了对应的解决方案。

## 特性

- 支持设置默认备份目录
- 支持导入多种第三方输入法词库
- 内置并裁剪了 `imewlconverter` 转换内核
- 自动把转换结果写入 SCIM 动态词库
- 支持从备份恢复

## 依赖

- macOS
- Python 3.10+
- .NET 10

## 许可证

本项目使用 GPL-3.0-or-later。

项目集成了经过裁剪的 `imewlconverter` 转换内核，因此整体以 GPL-3.0-or-later 发布。

## 使用说明

先克隆项目并进入目录：

```bash
git clone https://github.com/KexinyingLife/SCIMLexiconBridge.git
cd SCIMLexiconBridge
```

直接运行项目脚本时，如果不带参数，会进入交互式菜单：

```bash
./scim-lexicon-bridge.command
```

菜单里可以直接完成：

- 设置默认备份目录
- 导入词库
- 列出备份
- 恢复备份
- 查看支持格式

如果你更喜欢明确的子命令，也可以继续用下面这些命令。

先设置默认备份目录：

```bash
python3 -m scim_lexicon_bridge.cli config --backup-dir "/path/to/backups"
```

导入词库：

```bash
python3 -m scim_lexicon_bridge.cli import --input-format scel /path/to/file.scel
```

也可以一次导入多个文件：

```bash
python3 -m scim_lexicon_bridge.cli import --input-format rime file1.dict.yaml file2.dict.yaml
```

列出备份：

```bash
python3 -m scim_lexicon_bridge.cli list-backups
```

恢复备份：

```bash
python3 -m scim_lexicon_bridge.cli restore --backup "/path/to/backup-20260316-130000"
```

也可以直接用项目自带的启动脚本：

```bash
./scim-lexicon-bridge.command config --backup-dir "/path/to/backups"
./scim-lexicon-bridge.command import --input-format scel /path/to/file.scel
./scim-lexicon-bridge.command menu
```

## 支持的输入格式

实际支持的格式以内置转换内核输出为准，目前包括：

- `bdict`
- `bdpy`
- `fit`
- `ggpy`
- `libpy`
- `plist`
- `pyjj`
- `qcel`
- `qpyd`
- `qqpy`
- `rime`
- `scel`
- `self`
- `zgpy`

## 风险说明

这个项目依赖的是 Apple 私有的 SCIM 动态词库路径，不是 Apple 官方公开支持的导入入口，这意味着：macOS 更新后内部结构可能变化，且某些系统版本可能会重建一部分辅助数据库。

## 已知限制

- 超大词库导入后，极少数多音词是否准确取决于源词库本身
- 如果源词库没有显式拼音，最终质量取决于 `imewlconverter` 的转换结果
- 本项目目前只针对 macOS 自带简体拼音做过验证
- 不建议小内存用户导入过多词库内容，本机测试在190万的规模下，大概占用500MB内存

## 致谢

- [studyzy/imewlconverter][1]

## 第三方组件说明

项目中的 `converter_engine/` 不是对上游仓库的完整复制，而是从 `imewlconverter` 中裁剪并重组出的最小转换内核，只保留了本项目实际需要的命令行入口、核心转换逻辑和资源文件。

[1]:	https://github.com/studyzy/imewlconverter
