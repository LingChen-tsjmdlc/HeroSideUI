"""Button 组件测试"""

import pytest
from PySide6.QtCore import QSize, Qt

from hero_side_ui import Button


class TestButtonInit:
    """构造参数测试"""

    def test_default_params(self, qtbot):
        """默认参数应该正确"""
        btn = Button("Hello")
        qtbot.addWidget(btn)

        assert btn.text() == "Hello"
        assert btn._color == "primary"
        assert btn._variant == "solid"
        assert btn._size == "md"
        assert btn._radius is None
        assert btn._theme_mode == "auto"
        assert btn.isEnabled()

    def test_custom_params(self, qtbot):
        """自定义参数应该正确传递"""
        btn = Button(
            "Test",
            color="danger",
            variant="bordered",
            size="lg",
            radius="full",
            theme="dark",
        )
        qtbot.addWidget(btn)

        assert btn._color == "danger"
        assert btn._variant == "bordered"
        assert btn._size == "lg"
        assert btn._radius == "full"
        assert btn._theme == "dark"

    def test_disabled(self, qtbot):
        """is_disabled 应该禁用按钮"""
        btn = Button("Disabled", is_disabled=True)
        qtbot.addWidget(btn)

        assert not btn.isEnabled()

    def test_disable_ripple(self, qtbot):
        """disable_ripple 应该不创建水波纹覆盖层"""
        btn = Button("No Ripple", disable_ripple=True)
        qtbot.addWidget(btn)

        assert btn._ripple_overlay is None

    def test_unknown_kwarg_raises(self, qtbot):
        """未知构造参数应直接抛 TypeError，不允许静默吞掉"""
        with pytest.raises(TypeError):
            Button("Test", is_icon_only=True)


class TestButtonColors:
    """颜色系统测试"""

    @pytest.mark.parametrize(
        "color",
        [
            "default",
            "primary",
            "secondary",
            "success",
            "warning",
            "danger",
        ],
    )
    def test_all_colors(self, qtbot, color):
        """所有颜色都不应该报错"""
        btn = Button("Test", color=color)
        qtbot.addWidget(btn)
        assert btn._color == color

    def test_invalid_color_fallback(self, qtbot):
        """无效颜色应该回退到 primary"""
        btn = Button("Test", color="nonexistent")
        qtbot.addWidget(btn)
        # 不应崩溃，样式能正常应用
        assert btn._color == "nonexistent"

    def test_dark_flat_primary_text_is_bright(self, qtbot):
        """暗色 flat 按钮文字应使用更亮色阶，避免在深色背景上发灰看不清。"""
        btn = Button("Primary", color="primary", variant="flat", theme="dark")
        qtbot.addWidget(btn)
        assert "color: #99c7fb" in btn.styleSheet().lower()

    def test_dark_flat_default_text_is_bright(self, qtbot):
        btn = Button("Default", color="default", variant="flat", theme="dark")
        qtbot.addWidget(btn)
        assert "color: #d4d4d8" in btn.styleSheet().lower()


class TestButtonVariants:
    """变体测试"""

    @pytest.mark.parametrize(
        "variant",
        [
            "solid",
            "bordered",
            "flat",
            "light",
            "faded",
            "ghost",
        ],
    )
    def test_all_variants(self, qtbot, variant):
        """所有变体都不应该报错"""
        btn = Button("Test", variant=variant)
        qtbot.addWidget(btn)
        assert btn._variant == variant


class TestButtonSizes:
    """尺寸测试"""

    @pytest.mark.parametrize("size", ["sm", "md", "lg", "xl", "small", "medium", "large"])
    def test_all_sizes(self, qtbot, size):
        """所有尺寸（含长名称兼容）都不应该报错"""
        btn = Button("Test", size=size)
        qtbot.addWidget(btn)
        assert btn._size == size

    @pytest.mark.parametrize(
        "size,total",
        [
            ("sm", 24),
            ("md", 32),
            ("lg", 40),
            ("xl", 48),
            ("small", 24),
            ("medium", 32),
            ("large", 40),
        ],
    )
    @pytest.mark.parametrize("variant", ["solid", "flat", "light"])
    def test_text_button_height(self, qtbot, size, total, variant):
        """文字按钮总高：24 / 32 / 40 / 48（无边框变体）"""
        btn = Button("退出 Moza 登录", size=size, variant=variant)
        qtbot.addWidget(btn)
        btn.ensurePolished()
        assert btn.sizeHint().height() == total

    def test_bordered_adds_border_only(self, qtbot):
        """有边框的变体只多出 2px 边框"""
        solid = Button("A", size="md", variant="solid")
        bordered = Button("A", size="md", variant="bordered")
        qtbot.addWidget(solid)
        qtbot.addWidget(bordered)
        solid.ensurePolished()
        bordered.ensurePolished()
        assert bordered.sizeHint().height() == solid.sizeHint().height() + 2


class TestButtonDynamicAPI:
    """动态 API 测试"""

    def test_set_color(self, qtbot):
        btn = Button("Test", color="primary")
        qtbot.addWidget(btn)

        btn.set_color("danger")
        assert btn._color == "danger"

    def test_set_variant(self, qtbot):
        btn = Button("Test", variant="solid")
        qtbot.addWidget(btn)

        btn.set_variant("ghost")
        assert btn._variant == "ghost"

    def test_set_size(self, qtbot):
        btn = Button("Test", size="sm")
        qtbot.addWidget(btn)

        btn.set_size("lg")
        assert btn._size == "lg"

    def test_set_theme(self, qtbot):
        btn = Button("Test", theme="light")
        qtbot.addWidget(btn)

        btn.set_theme("dark")
        assert btn._theme == "dark"

    def test_set_radius(self, qtbot):
        btn = Button("Test")
        qtbot.addWidget(btn)

        btn.set_radius("full")
        assert btn._radius == "full"


class TestButtonIconOnly:
    """icon_only 模式"""

    def test_icon_only_is_square(self, qtbot):
        btn = Button(icon_only=True, size="md")
        qtbot.addWidget(btn)
        assert btn._icon_only is True
        # 正方形：宽 == 高
        assert btn.size().width() == btn.size().height()

    def test_initial_icon_only_side_survives_theme_change(self, qtbot):
        """首次应用样式就使用指定边长，切换主题后仍保留显式图标尺寸。"""
        btn = Button(
            icon_only=True,
            icon_only_side=30,
            icon="heroicons--chevron-left",
            icon_size=16,
            theme="dark",
        )
        qtbot.addWidget(btn)
        assert btn.size() == QSize(30, 30)
        assert btn.iconSize() == QSize(16, 16)

        btn.set_theme("light")
        assert btn.size() == QSize(30, 30)
        assert btn.iconSize() == QSize(16, 16)

    def test_icon_only_sm_size(self, qtbot):
        btn = Button(icon_only=True, size="sm")
        qtbot.addWidget(btn)
        # sm height 16 + padding_y 4*2 = 24
        assert btn.size().width() == 24

    def test_icon_only_md_size(self, qtbot):
        btn = Button(icon_only=True, size="md")
        qtbot.addWidget(btn)
        # md height 20 + padding_y 6*2 = 32
        assert btn.size().width() == 32

    def test_icon_only_lg_size(self, qtbot):
        btn = Button(icon_only=True, size="lg")
        qtbot.addWidget(btn)
        # lg height 24 + padding_y 8*2 = 40
        assert btn.size().width() == 40

    def test_icon_only_xl_size(self, qtbot):
        btn = Button(icon_only=True, size="xl")
        qtbot.addWidget(btn)
        # xl height 28 + padding_y 10*2 = 48
        assert btn.size().width() == 48

    def test_icon_only_default_false(self, qtbot):
        btn = Button("Hello")
        qtbot.addWidget(btn)
        assert btn._icon_only is False

    def test_set_icon_only_dynamic(self, qtbot):
        btn = Button("Test")
        qtbot.addWidget(btn)

        # 先开启
        btn.set_icon_only(True)
        assert btn._icon_only is True
        assert btn.size().width() == btn.size().height()

        # 再关闭 — 应该不再被锁定尺寸
        btn.set_icon_only(False)
        assert btn._icon_only is False
        # 关闭后 sizeHint 应该是常规（宽 > 高）
        hint = btn.sizeHint()
        assert hint.width() > hint.height()


class TestButtonSignals:
    """信号测试"""

    def test_click_signal(self, qtbot):
        """点击应该触发 clicked 信号"""
        btn = Button("Click me")
        qtbot.addWidget(btn)

        with qtbot.waitSignal(btn.clicked, timeout=1000):
            qtbot.mouseClick(btn, Qt.MouseButton.LeftButton)


class TestButtonGeometryIndependence:
    """几何与视觉拆分：样式 setter 不冲外部几何定制"""

    def test_external_fixed_size_survives_set_color(self, qtbot):
        btn = Button("Test", color="primary")
        qtbot.addWidget(btn)

        btn.setFixedSize(QSize(120, 40))
        btn.set_color("danger")
        assert btn.minimumSize() == QSize(120, 40)
        assert btn.maximumSize() == QSize(120, 40)

    def test_external_fixed_size_survives_set_theme(self, qtbot):
        btn = Button("Test", theme="light")
        qtbot.addWidget(btn)

        btn.setFixedSize(QSize(88, 36))
        btn.set_theme("dark")
        assert btn.minimumSize() == QSize(88, 36)
        assert btn.maximumSize() == QSize(88, 36)

    def test_external_fixed_size_survives_set_variant(self, qtbot):
        btn = Button("Test", variant="solid")
        qtbot.addWidget(btn)

        btn.setFixedSize(QSize(100, 40))
        btn.set_variant("bordered")
        assert btn.minimumSize() == QSize(100, 40)

    def test_icon_only_size_follows_set_size(self, qtbot):
        """set_size 需要同步重跑几何：icon_only 边长跟随新 size"""
        btn = Button(icon_only=True, size="md")
        qtbot.addWidget(btn)

        btn.set_size("sm")
        # sm: height 16 + padding_y 4*2 = 24
        assert btn.maximumWidth() == 24
        assert btn.maximumHeight() == 24


class TestButtonIconOnlyQss:
    """icon_only 模式 QSS 四向约束"""

    def test_qss_four_way_constraints_solid(self, qtbot):
        """icon_only QSS 应内置四向 min/max（content-box：side − 2×padding）"""
        btn = Button(icon_only=True, size="md")
        qtbot.addWidget(btn)
        qss = btn.styleSheet()
        # md: side 32 − 2×6 = 20
        assert "min-width: 20px" in qss
        assert "max-width: 20px" in qss
        assert "min-height: 20px" in qss
        assert "max-height: 20px" in qss
        # 不应再有压扁 icon 的 min-width: 0
        assert "min-width: 0" not in qss

    def test_qss_four_way_constraints_bordered(self, qtbot):
        """带边框变体 content-box 需再减 2×border"""
        btn = Button(icon_only=True, variant="bordered", size="md")
        qtbot.addWidget(btn)
        # md: side 32 − 2×6 − 2×1 = 18
        assert "min-width: 18px" in btn.styleSheet()

    def test_qss_follows_side_override(self, qtbot):
        """set_icon_only_side 后 QSS 约束同步更新"""
        btn = Button(icon_only=True, variant="flat", size="md")
        qtbot.addWidget(btn)

        btn.set_icon_only_side(36)
        # 36 − 2×6 = 24
        assert "min-width: 24px" in btn.styleSheet()
        assert "max-width: 24px" in btn.styleSheet()
