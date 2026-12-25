# HeroSideUI

基于 PySide6、采用 [HeroUI v2](https://v2.heroui.com/) 设计风格的 Python 桌面组件库。组件接入 Qt 布局和信号，提供统一的配色、字体、圆角与亮暗主题。

## 快速开始

### 环境要求

- Python 3.10–3.14
- PySide6 Essentials 6.11+
- [uv](https://docs.astral.sh/uv/) 包管理器（推荐）

### 安装

```bash
# 安装组件库
pip install herosideui

# 或从源码
git clone https://github.com/LingChen-tsjmdlc/HeroSideUI
cd HeroSideUI
uv sync
```

### 基本用法

```python
import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout

from hero_side_ui import HeroSideUIProvider, Button

app = QApplication(sys.argv)

# 在创建组件前初始化全局配置
HeroSideUIProvider.setup(app, theme="light")  # "auto" / "light" / "dark"

window = QWidget()
layout = QVBoxLayout(window)

btn = Button("Click me", color="primary", variant="solid")
btn.clicked.connect(lambda: print("clicked!"))
layout.addWidget(btn)

window.show()
app.exec()
```

媒体组件另需安装可选依赖。

```bash
pip install "herosideui[media]"
```

### 运行示例

在源码仓库根目录执行。

```bash
uv run python examples/button/demo.py
uv run python examples/input/demo.py
uv run python examples/splash_screen/demo.py
uv run --extra media python examples/audio_player/demo.py
uv run --extra media python examples/video_player/demo.py
```

[SplashScreen 示例](examples/splash_screen/demo.py)启动后进入组件展厅。各组件示例位于 `examples/<组件>/demo.py`。

## 文档

- [组件 API](docs/README.md)
- [主题定制](docs/theme-customization.md)
- [运行期主题切换](docs/theme_provider.md)
- [组件宽度](docs/width.md)
- [统一文本右键菜单](docs/theme-customization.md#39-统一文本右键菜单)

## 参与开发

- [贡献指南](CONTRIBUTING.md)包含开发环境、测试、代码检查和提交约定。
- [架构约定](REFACTORING.md)
- [性能测试与测量记录](docs/performance/README.md)
- [发布指南](docs/PUBLISHING.md)

## 鸣谢

- [HeroUI](https://heroui.com/)
- [Qt / PySide6](https://doc.qt.io/qtforpython-6/)
- [pyside-iconify](https://github.com/LingChen-tsjmdlc/pyside-iconify)

## License

[MIT](LICENSE)
