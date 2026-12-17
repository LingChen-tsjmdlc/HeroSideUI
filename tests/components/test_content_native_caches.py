"""验证内容缓存的失效、原生文本几何和按需面板生命周期。"""

import os

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QTextCursor
from PySide6.QtWidgets import QWidget

from hero_side_ui import CodeEditor, ColorPicker, Markdown, NumberInput, Text, VideoPlayer
from hero_side_ui._shared.images.loader import ImageLoader
from hero_side_ui.components.code_block._label import CodeLabel
from hero_side_ui.components.markdown._parser import parse


def test_image_source_replacement_discards_queued_results(qapp, tmp_path):
    """快速替换本地来源只交付最后一次加载的结果。"""
    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    path = tmp_path / "image.png"
    assert image.save(str(path))
    loader = ImageLoader(qapp)
    received = []
    failed = []
    loader.loaded.connect(lambda pixmap: received.append(pixmap.toImage().pixelColor(0, 0)))
    loader.failed.connect(lambda: failed.append(True))
    loader.load(str(tmp_path / "missing.png"))
    loader.load(str(path))
    image.fill(QColor("blue"))
    loader.load(image)
    qapp.processEvents()
    assert received == [QColor("blue")]
    assert not failed
    loader.deleteLater()


def test_image_file_and_image_mutation_invalidate_cache(qapp, tmp_path):
    """文件时间戳与 QImage cacheKey 变化后重新解码。"""
    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    path = tmp_path / "image.png"
    assert image.save(str(path))
    loader = ImageLoader(qapp)
    received = []
    loader.loaded.connect(lambda pixmap: received.append(pixmap.toImage().pixelColor(0, 0)))
    loader.load(str(path))
    qapp.processEvents()
    previous = path.stat().st_mtime_ns
    image.fill(QColor("blue"))
    assert image.save(str(path))
    os.utime(path, ns=(previous + 1_000_000, previous + 1_000_000))
    loader.load(str(path))
    qapp.processEvents()
    loader.load(image)
    qapp.processEvents()
    image.fill(QColor("green"))
    loader.load(image)
    qapp.processEvents()
    assert received == [QColor("red"), QColor("blue"), QColor("blue"), QColor("green")]
    loader.deleteLater()


def test_markdown_cache_preserves_block_identity_and_token_isolation(qtbot):
    """未变化块保持身份，调用方修改语法树不会污染缓存。"""
    text = "# title\n\n[link](https://example.com)\n\nlast"
    first = parse(text)
    first.children[1].children[0].children[0].attrs["href"] = "changed"
    second = parse(text)
    assert second.children[1].children[0].children[0].attrs["href"] == "https://example.com"
    widget = Markdown(text)
    qtbot.addWidget(widget)
    original = [widget.layout().itemAt(index).widget() for index in range(3)]
    widget.set_markdown(text + " changed")
    assert widget.layout().itemAt(0).widget() is original[0]
    assert widget.layout().itemAt(1).widget() is original[1]
    assert widget.layout().itemAt(2).widget() is not original[2]
    widget.show()
    widget.set_markdown(text + " again")
    assert widget.layout().itemAt(2).widget().isVisible()
    widget.set_theme("dark")
    current = [widget.layout().itemAt(index).widget() for index in range(3)]
    widget.set_theme("light")
    reference = Markdown(text + " again", theme="light")
    qtbot.addWidget(reference)
    widget.setFixedSize(360, 240)
    reference.setFixedSize(widget.size())
    reference.show()
    widget.layout().activate()
    reference.layout().activate()
    qtbot.waitUntil(lambda: widget.layout().itemAt(0).widget().width() == 360)
    for index, block in enumerate(current):
        assert widget.layout().itemAt(index).widget() is block
        assert block.text() == reference.layout().itemAt(index).widget().text()
        expected = reference.layout().itemAt(index).widget()
        assert block.font() == expected.font()
        assert block.grab().toImage() == expected.grab().toImage()


def test_markdown_footnotes_and_custom_renderer_invalidate(qtbot):
    """脚注变化刷新引用块，自定义渲染器每次得到独立节点。"""
    widget = Markdown("body[^a]\n\n[^a]: first")
    qtbot.addWidget(widget)
    original = widget.layout().itemAt(0).widget()
    widget.set_markdown("body[^a]\n\n[^a]: second")
    assert widget.layout().itemAt(0).widget() is not original
    calls = []

    def render(context):
        """记录调用并验证回调修改仅属于当前解析。

        Args:
            context: 当前块的渲染上下文。

        Returns:
            归属渲染宿主的自定义控件。
        """
        calls.append(context.node.children[0].content)
        context.node.children[0].token.content = "mutated"
        return QWidget(context.parent)

    custom = Markdown("original", block_renderers={"paragraph": render})
    qtbot.addWidget(custom)
    custom.set_markdown("original")
    assert calls == ["original", "original"]


def test_markdown_reorders_and_removes_retained_blocks(qtbot):
    """内容顺序变化复用原控件，删除块后布局中没有残留。"""
    widget = Markdown("first\n\nsecond\n\nthird")
    qtbot.addWidget(widget)
    original = [widget.layout().itemAt(index).widget() for index in range(3)]
    widget.set_markdown("third\n\nfirst\n\nsecond")
    assert [widget.layout().itemAt(index).widget() for index in range(3)] == [
        original[2],
        original[0],
        original[1],
    ]
    widget.set_markdown("first\n\nthird")
    assert widget.layout().count() == 2
    assert [widget.layout().itemAt(index).widget() for index in range(2)] == [
        original[0],
        original[2],
    ]


def test_code_editor_unicode_replacement_and_theme_reuses_lex(qtbot, monkeypatch):
    """Qt UTF16 偏移、整段替换和主题变化保持高亮正确。"""
    from hero_side_ui.components.code_editor import _pygments_highlighter as module

    source = 'value = "😀" + 123\ntext = """first\nsecond"""'
    editor = CodeEditor(source, language="python")
    qtbot.addWidget(editor)
    highlighter = editor._highlighter
    notifications = []
    editor.text_changed.connect(notifications.append)
    highlighter.rescan()
    block = editor._edit.document().firstBlock()
    ranges = [
        (span.start, span.length, span.format.foreground().color())
        for span in block.layout().formats()
    ]
    assert any(start == 15 and length == 3 for start, length, _ in ranges)
    monkeypatch.setattr(
        module, "lex_tokens", lambda *_args, **_kwargs: pytest.fail("unexpected lex")
    )
    highlighter.set_theme("light")
    editor.set_value(source)
    highlighter.rescan()
    assert [(span.start, span.length) for span in block.layout().formats()] == [
        (start, length) for start, length, _ in ranges
    ]
    cursor = editor._edit.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    assert editor.value() == source
    assert not notifications


@pytest.mark.parametrize("wrap", [False, True])
def test_code_label_hint_matches_qt_after_geometry_changes(qtbot, wrap):
    """缓存和原生 QLabel 在字体、宽度与边距变化后给出相同尺寸。"""
    text = '<div style="white-space:pre">😀 value = 123</div>' * 4
    cached = CodeLabel(text, rich_text=True)
    reference = Text(text, rich_text=True)
    qtbot.addWidget(cached)
    qtbot.addWidget(reference)
    for size in (12, 18, 14):
        for widget in (cached, reference):
            widget.setWordWrap(wrap)
            widget.setTextFormat(Qt.TextFormat.RichText)
            font = widget.font()
            font.setPixelSize(size)
            widget.setFont(font)
            widget.setContentsMargins(size, 3, 5, 7)
            widget.setMaximumWidth(220)
        assert cached.sizeHint() == reference.sizeHint()
        assert cached.sizeHint() == reference.sizeHint()
        assert cached.grab().toImage() == reference.grab().toImage()


def test_code_label_custom_properties_use_native_measurement(qtbot):
    """调用方动态属性或独立样式不进入共享尺寸缓存。"""
    from hero_side_ui.components.code_block._label import _HINTS

    cached = CodeLabel("<b>value = 123</b>", rich_text=True)
    reference = Text("<b>value = 123</b>", rich_text=True)
    qtbot.addWidget(cached)
    qtbot.addWidget(reference)
    for widget in (cached, reference):
        widget.setProperty("customRole", "large")
        widget.setStyleSheet('*[customRole="large"] { padding: 8px; }')
    previous = len(_HINTS)
    assert cached.sizeHint() == reference.sizeHint()
    assert len(_HINTS) == previous


def test_hidden_stepper_materializes_current_state(qtbot):
    """隐藏步进器按需创建，显示时继承禁用状态与当前数值。"""
    widget = NumberInput(value=3, hide_stepper=True)
    qtbot.addWidget(widget)
    assert widget._stepper_widget is None
    widget.set_is_disabled(True)
    widget.set_theme("dark")
    assert widget._stepper_widget is None
    widget.set_hide_stepper(False)
    assert not widget._stepper._up_btn.isEnabled()
    widget.set_is_disabled(False)
    widget._stepper._up_btn.click()
    assert widget.value() == 4


def test_closed_color_picker_defers_panel_and_reuses_editor(qtbot):
    """闭合态设置颜色与主题后首开按最新状态物化。"""
    picker = ColorPicker(disable_animation=True)
    qtbot.addWidget(picker)
    picker.set_value("#123456")
    picker.set_theme("dark")
    picker.set_professional(True)
    assert picker._editor_widget is None
    picker.show()
    picker.open()
    editor = picker._editor
    assert not editor._formats._popup_built
    assert all(field._end_content._hold_timer_widget is None for field in editor._fields.values())
    assert editor.color() == QColor("#123456")
    assert editor._professional.isVisible()
    picker.close()
    picker.open()
    assert picker._editor is editor


def test_color_picker_font_changes_refit_professional_fields(qtbot):
    """全局字体变化后，专业通道按最新输入字体重新适配。"""
    from hero_side_ui.core import FontProvider

    picker = ColorPicker(professional=True, disable_animation=True)
    qtbot.addWidget(picker)
    picker.show()
    picker.open()
    editor = picker._editor
    provider = FontProvider.instance()
    previous = provider.family
    try:
        assert provider.is_registered(editor)
        with qtbot.waitSignal(editor.size_changed):
            provider.set_family("Arial")
        assert all(field.line_edit.font().family() == "Arial" for field in editor._fields.values())
    finally:
        provider.set_family(previous)


def test_video_settings_deferred_and_restored_with_current_state(qtbot):
    """设置读取、首次点击与自定义替换都走稳定内容入口。"""
    player = VideoPlayer(disable_animation=True)
    qtbot.addWidget(player)
    controls = player._controls
    assert controls._default_settings is None
    player.show()
    controls.settings.open()
    assert controls._default_settings is not None
    controls.settings.close()
    player.set_fit("cover")
    player.set_loop(True)
    original = player.settings_content()
    assert original.fit_select.selected_key() == "cover"
    assert original.loop_switch.isChecked()
    assert player.settings_content() is original
    custom = QWidget()
    player.set_settings_content(custom)
    assert player.settings_content() is custom
    player.set_settings_content(None)
    assert controls._settings_pending
    assert player.settings_content().fit_select.selected_key() == "cover"
    player.close()


def test_code_editor_multiline_edits_and_unknown_language(qtbot):
    """跨行字符串边界编辑与未知语言切换清除过期格式。"""
    editor = CodeEditor('text = """first\nsecond\nthird"""\nvalue = 123', language="python")
    qtbot.addWidget(editor)
    editor.set_value('text = "first"\nsecond = 456\nthird = 789\nvalue = 123')
    editor._rescan_highlight()
    reference = CodeEditor(editor.value(), language="python")
    qtbot.addWidget(reference)
    for number in range(4):
        actual = editor._edit.document().findBlockByNumber(number).layout().formats()
        expected = reference._edit.document().findBlockByNumber(number).layout().formats()
        assert [(span.start, span.length, span.format) for span in actual] == [
            (span.start, span.length, span.format) for span in expected
        ]
    editor.set_language("unknown-content-language")
    assert not editor._highlighter._cache
    assert not editor._edit.document().firstBlock().layout().formats()


@pytest.mark.parametrize(
    "name", ["lab-l", "lab-a", "lab-b", "rgb-r", "rgb-g", "rgb-b", "hsb-h", "hsb-s"]
)
def test_color_plane_sampling_matches_original_conversion(qapp, name):
    """所有采样像素与原始通道转换保持相同的颜色与 Alpha。"""
    from hero_side_ui._shared.color_selection import color_from_channels
    from hero_side_ui.components.color_picker._plane import PLANE_MODES, _plane_image

    mode = PLANE_MODES[name]
    _, low, high, _ = mode.axes[mode.axis]
    for fixed in (low, (low + high) / 2, high):
        image = _plane_image(mode, fixed)
        values = [0.0] * 3
        values[mode.axis] = fixed
        _, x_low, x_high, _ = mode.axes[mode.x]
        _, y_low, y_high, _ = mode.axes[mode.y]
        for y in range(image.height()):
            values[mode.y] = y_high - (y_high - y_low) * y / (image.height() - 1)
            for x in range(image.width()):
                values[mode.x] = x_low + (x_high - x_low) * x / (image.width() - 1)
                expected = color_from_channels(mode.model, values, 1)[0]
                assert image.pixelColor(x, y).getRgb() == expected.getRgb()


def test_video_surface_paints_injected_native_frame(qtbot):
    """原生视频帧绘制正确响应裁切和尺寸变化。"""
    from PySide6.QtMultimedia import QVideoFrame, QVideoSink

    from hero_side_ui.components.media_player._video_surface import VideoSurface

    sink = QVideoSink()
    surface = VideoSurface(sink, theme="dark")
    qtbot.addWidget(surface)
    surface.resize(120, 120)
    image = QImage(160, 90, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    frame = QVideoFrame(image)
    assert frame.isValid()
    sink.setVideoFrame(frame)
    surface.show()
    captured = surface.grab().toImage()
    assert captured.pixelColor(60, 60).red() > 240
    assert captured.pixelColor(60, 3).red() < 100
    surface.set_fit("cover")
    captured = surface.grab().toImage()
    assert captured.pixelColor(60, 3).red() > 240
    sink.setVideoFrame(QVideoFrame())
    assert surface._native_size.isEmpty()


@pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("background", ["transparent", "#222222"])
def test_palette_background_matches_original_pixels(qtbot, dpr, theme, background):
    """色板保留高 DPI 圆角、透明底纹与实际宿主混合像素。"""
    from PySide6.QtCore import QPoint, QRectF
    from PySide6.QtGui import QPainter, QPixmap

    from hero_side_ui._shared.color_paint import paint_swatch
    from hero_side_ui.components.color_palette._swatches import _PaletteSwatch, _SwatchGrid

    grid = _SwatchGrid(1, 1, 24, theme, scroll_columns=1, disable_animation=True)
    qtbot.addWidget(grid)
    for color in (QColor("red"), QColor(1, 128, 240, 120)):
        swatch = _PaletteSwatch(color, "test", 24, 0, grid)
        swatch.theme = theme
        swatch.setAutoFillBackground(False)
        actual = QPixmap(round(24 * dpr), round(24 * dpr))
        actual.setDevicePixelRatio(dpr)
        actual.fill(QColor(background))
        with QPainter(actual) as painter:
            swatch.render(painter, QPoint(), renderFlags=QWidget.RenderFlag.DrawChildren)
        expected = QPixmap(actual.size())
        expected.setDevicePixelRatio(dpr)
        expected.fill(QColor(background))
        with QPainter(expected) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            paint_swatch(painter, QRectF(3, 3, 18, 18), color, theme)
        assert actual.toImage() == expected.toImage()


def test_code_editor_gutter_limits_paint_to_visible_lines(qtbot, monkeypatch):
    """长文档行号栏只绘制与裁剪区域相交的行。"""
    from PySide6.QtGui import QPainter

    from hero_side_ui.components.code_editor import _gutter

    editor = CodeEditor("\n".join(str(index) for index in range(1000)), max_lines=2000)
    qtbot.addWidget(editor)
    editor.resize(480, 240)
    editor.show()
    editor._sync_gutter()
    painted = []

    class CountingPainter(QPainter):
        """记录行号绘制，同时完成真实原生绘制。"""

        def drawText(self, *args):
            """记录文本后交给原生画家。

            Args:
                *args: Qt 绘制参数。

            Returns:
                原生绘制结果。
            """
            painted.append(args[-1])
            return super().drawText(*args)

    monkeypatch.setattr(_gutter, "QPainter", CountingPainter)
    editor._gutter.grab()
    assert 1 <= len(painted) <= editor._gutter.height() // editor._gutter._line_height + 2
    assert editor._gutter._visible_to == 1000


def test_python_document_lexer_matches_original_after_local_edits():
    """长文局部编辑保留多行字符串、前瞻和非 BMP 字符的完整词法。"""
    from random import Random

    from pygments.lexers.python import PythonLexer

    from hero_side_ui.components.code_editor._python_lexer import PythonDocumentLexer

    lexer = PythonLexer(stripnl=False)
    cached = PythonDocumentLexer(lexer)
    source = "\n".join(
        [
            "import sys",
            'text = """first',
            "second 😀",
            'third"""',
            "match text:",
            '    case "first":',
            '        print(f"{text!r}")',
            "result = 1 + \\",
            "    2",
            "",
            '"""docstring"""',
        ]
        * 20
    )
    random = Random(20261217)
    for _ in range(120):
        assert cached.scan(source) == list(
            lexer.get_tokens_unprocessed(lexer._preprocess_lexer_input(source))
        )
        position = random.randrange(len(source) + 1)
        end = min(len(source), position + random.randrange(12))
        source = (
            source[:position]
            + random.choice(["\n", '"""', "'", "# comment\n", "😀", "\\", "    ", "value = 123\n"])
            + source[end:]
        )


def test_long_python_editor_local_edits_match_full_highlighting(qtbot):
    """长文前中后段插入与删除只复用仍有效的高亮块。"""
    source = "\n".join(f'value_{index} = "中文😀" + {index}' for index in range(300))
    editor = CodeEditor(source, language="python", max_lines=2000)
    qtbot.addWidget(editor)
    for number, replacement in (
        (299, "# ending"),
        (130, 'text = """'),
        (134, '"""'),
        (130, "# removed opener"),
        (0, "# first"),
    ):
        block = editor._edit.document().findBlockByNumber(number)
        cursor = QTextCursor(block)
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        cursor.insertText(replacement)
        editor._rescan_timer.stop()
        editor._rescan_highlight()
        # 原生全文词法结果单独生成，比较每块 UTF16 范围。
        from hero_side_ui._shared.code.tokens import lex_tokens

        expected = {}
        row, offset = 0, 0
        for token, value in lex_tokens(editor.value(), "python"):
            for index, part in enumerate(value.split("\n")):
                if index:
                    row += 1
                    offset = 0
                length = len(part.encode("utf-16-le")) // 2
                if part:
                    expected.setdefault(row, []).append((offset, offset + length, token))
                offset += length
        assert editor._highlighter._cache == expected


@pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
def test_code_block_native_snapshot_tracks_selection_and_theme(qtbot, monkeypatch, dpr):
    """原生富文本快照保留选区、主题和字体变化后的实际像素。

    Args:
        qtbot: Qt 控件夹具。
        monkeypatch: 原生绘制对照替换。
        dpr: 截图设备缩放。
    """
    from PySide6.QtGui import QPixmap

    from hero_side_ui import CodeBlock
    from hero_side_ui.components.code_block._label import _PAINTS

    widget = CodeBlock("value = 123\ntext = '中文😀'", language="python", theme="light")
    qtbot.addWidget(widget)
    widget.resize(420, 180)
    widget.show()
    label = widget._code_label
    for theme, start in (("light", 0), ("dark", 3), ("light", 12)):
        widget.set_theme(theme)
        label.setSelection(start, 5)
        images = []
        for native in (False, True):
            _PAINTS.clear()
            with monkeypatch.context() as patch:
                if native:
                    patch.setattr(CodeLabel, "paintEvent", Text.paintEvent)
                image = QPixmap(round(widget.width() * dpr), round(widget.height() * dpr))
                image.setDevicePixelRatio(dpr)
                image.fill(Qt.GlobalColor.transparent)
                widget.render(image)
                images.append(image.toImage())
        assert images[0] == images[1]
        assert label.hasSelectedText()


@pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
def test_palette_grid_snapshot_matches_native_after_scroll_and_selection(qtbot, monkeypatch, dpr):
    """共享底图在滚动、选色、主题和独立色块截图后保持原生像素。

    Args:
        qtbot: Qt 控件夹具。
        monkeypatch: 原生绘制对照替换。
        dpr: 截图设备缩放。
    """
    from PySide6.QtGui import QPixmap

    from hero_side_ui import ColorPalette
    from hero_side_ui.components.color_palette._swatches import _SwatchContent
    from tests.components._color_selection_helpers import _host

    palette = ColorPalette(disable_animation=True, theme="light")
    _host(qtbot, palette)
    palette.open()
    popup = palette._popover
    for theme, offset in (("light", 0), ("dark", 33), ("light", 79), ("dark", 0)):
        palette.set_theme(theme)
        palette._grids[0].horizontalScrollBar().setValue(offset)
        swatch = palette._rows[2][3]
        swatch.color.setRgb(160, 80, 25, 140)
        hidden = palette._rows[0][1]
        hidden.setVisible(theme == "light")
        swatch.selected = True
        swatch.update()
        images = []
        for native in (False, True):
            with monkeypatch.context() as patch:
                if native:

                    def native_content(self, event):
                        """让色块分别执行原生绘制。

                        Args:
                            self: 色组内容宿主。
                            event: Qt 绘制事件。
                        """
                        self.pixmap = None
                        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)

                    patch.setattr(_SwatchContent, "paintEvent", native_content)
                image = QPixmap(round(popup.width() * dpr), round(popup.height() * dpr))
                image.setDevicePixelRatio(dpr)
                image.fill(Qt.GlobalColor.transparent)
                popup.render(image)
                images.append(image.toImage())
        assert images[0] == images[1]
        original = swatch.grab().toImage()
        swatch.repaint()
        assert swatch.grab().toImage() == original
    palette.close()


def test_screen_picker_initial_preview_is_rendered_once(qtbot, monkeypatch):
    """构造时只渲染一次按钮预览并直接归属最终父控件。

    Args:
        qtbot: Qt 控件夹具。
        monkeypatch: 预览调用记录。
    """
    from hero_side_ui import ScreenColorPicker
    from hero_side_ui.components.screen_color_picker import screen_color_picker as module

    calls = []
    original = module.set_color_trigger_icon

    def preview(*args, **kwargs):
        """记录调用并保留真实预览绘制。

        Args:
            *args: 原预览位置参数。
            **kwargs: 原预览关键字参数。

        Returns:
            原预览绘制结果。
        """
        calls.append(args[0])
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "set_color_trigger_icon", preview)
    for theme in ("auto", "light", "dark"):
        calls.clear()
        widget = ScreenColorPicker(theme=theme)
        qtbot.addWidget(widget)
        assert calls == [widget.trigger_widget()]
        assert widget.trigger_widget().parentWidget() is widget
