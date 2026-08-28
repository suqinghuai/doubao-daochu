# 豆包聊天记录 HTML 导出工具

## 项目介绍

将同级目录下文件名以 `doubao` 开头的豆包 Markdown 聊天记录转换为 HTML、JSON 或 Excel 文件。HTML 保留图片和 Markdown 排版；JSON、Excel 将图片记录写为 `[图片]`。

## 快速开始

### 面向使用者(使用exe文件)

将 `doubao*.md` 文件放入工具所在目录，双击 exe 后按提示输入 `html`、`json` 或 `excel`，再按回车即可生成同名文件。直接按回车默认导出 HTML。


### 面向开发者（从源码运行）
```bash
# 克隆项目
git clone <项目地址>

# 进入项目目录
cd <项目目录>

# 激活虚拟环境
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

在聊天记录目录中运行程序：

```bash
python main.py
```

程序运行时输入导出格式：

```text
请输入导出格式（html/json/excel，直接回车默认为 html）：excel
```

程序会扫描 exe（或源码脚本）所在目录下全部 `doubao*.md` 文件，并在同一目录生成对应的 `.html`、`.json` 或 `.xlsx` 文件，不受启动时当前工作目录影响。已有同名文件时默认不会覆盖。处理结束后按任意键退出。

Linux/macOS 用户将虚拟环境激活命令替换为 `source venv/bin/activate` 即可。

## 实现方法

1. 扫描目标目录中的 `doubao*.md` 文件。
2. 识别 `我:` 和 `豆包:` 消息边界，解析豆包导出的图片实体 JSON。
3. HTML 使用 Python-Markdown 渲染消息正文并保留图片；JSON、Excel 将图片转换为 `[图片]`。
4. 默认在原目录生成同名输出文件；单个文件失败不会阻止其他文件继续转换。

## 交互输入

- 输入 `html`：导出保留图片和 Markdown 排版的 HTML。
- 输入 `json`：导出结构化 JSON，图片记录写为 `[图片]`。
- 输入 `excel`：导出 `.xlsx` 文件，图片记录写为 `[图片]`。
- 直接按回车：默认选择 `html`。

## 构建 exe

```bash
pyinstaller --onefile --name doubao-md-to-html main.py
```

生成的 exe 位于 `dist` 目录。将 exe 和 `doubao*.md` 文件放在同一目录，双击 exe 即可运行；程序会以 exe 所在目录作为输入输出目录。


## 版本日志

### v1.0.0    ----2026.8.28

- 支持批量转换 `doubao*.md`。
- 支持 UTF-8/UTF-8 BOM、中文路径和中文文件名。
- 支持图片实体、常用 Markdown 语法及移动端显示。
- 增加 HTML、JSON、Excel 三种导出格式。
- 增加运行时交互选择导出格式。


## 许可证

本项目采用 Prosperity Public License 2.0.0 许可证，详见 LICENSE 文件。


