"""验证启动画面的首帧、整窗内容和窗口交接。"""

import os
import subprocess
import sys
import textwrap

import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QLabel, QWidget
from shiboken6 import isValid

from hero_side_ui import SplashScreen
from hero_side_ui._shared.overlays import native_frame


def test_startup_import_and_first_paint_keep_core_lazy():
    """从公开入口到首帧期间不初始化全局设施。"""
    code = textwrap.dedent("""
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
        import sys

        app = QApplication([])
        from hero_side_ui import SplashScreen
        splash = SplashScreen(show_progress=True)

        def first():
            assert "hero_side_ui.core" not in sys.modules
            assert "hero_side_ui.themes" not in sys.modules
            assert "hero_side_ui.animation" not in sys.modules
            assert "hero_side_ui.components.progress" not in sys.modules
            print("first frame")
            app.exit(0)

        splash.first_frame_ready.connect(first)
        QTimer.singleShot(3000, lambda: app.exit(1))
        splash.show()
        sys.exit(app.exec())
        """)
    process = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        timeout=10,
        check=True,
    )
    assert process.stdout.strip() == "first frame"


def test_deferred_custom_content_observes_existing_state(qtbot):
    """首帧先发出，自定义控件随后出现并读到当前进度。"""
    events = []

    def factory(splash):
        """创建消费当前状态和后续变化的自定义内容。

        Args:
            splash: 正在挂载内容的启动窗口。

        Returns:
            显示当前状态的标签。
        """
        events.append(("factory", splash.stage(), splash.progress()))
        label = QLabel(splash.status())
        splash.status_changed.connect(label.setText)
        return label

    splash = SplashScreen(content_factory=factory)
    qtbot.addWidget(splash)
    splash.set_stage("config")
    splash.set_status("配置已就绪")
    splash.set_progress(42)
    splash.first_frame_ready.connect(lambda: events.append("first"))
    splash.content_ready.connect(lambda widget: events.append(widget))
    assert splash.content_widget().layout().count() == 0
    with qtbot.waitSignal(splash.content_ready, timeout=3000):
        splash.show()
    assert events[:2] == ["first", ("factory", "config", 42.0)]
    label = events[2]
    assert label.isVisible()
    assert label.parentWidget() is splash.content_widget()
    assert label.text() == "配置已就绪"
    splash.set_status("工作区已就绪")
    assert label.text() == "工作区已就绪"


def test_empty_full_window_slot_can_replace_content(qtbot):
    """全窗槽零边距，替换内容时销毁由组件持有的旧控件。"""
    splash = SplashScreen(content_mode="custom")
    qtbot.addWidget(splash)
    slot = splash.content_widget()
    assert slot.layout().count() == 0
    assert slot.layout().contentsMargins().isNull()
    old = QLabel("旧内容")
    splash.set_content(old)
    assert old.isHidden() or not old.isVisible()
    with qtbot.waitSignal(splash.content_ready, timeout=3000):
        splash.show()
    assert old.geometry() == slot.rect() == splash.rect()
    new = QLabel("新内容")
    with qtbot.waitSignal(splash.content_ready, timeout=1000) as signal:
        splash.set_content(new)
    assert signal.args == [new]
    qtbot.waitUntil(lambda: not isValid(old))
    splash.set_content(None)
    assert slot.layout().count() == 0


def test_setters_emit_only_effective_changes(qtbot):
    """阶段、文案和进度独立更新且有效值去重。"""
    splash = SplashScreen()
    qtbot.addWidget(splash)
    stage, status, progress = [], [], []
    splash.stage_changed.connect(stage.append)
    splash.status_changed.connect(status.append)
    splash.progress_changed.connect(progress.append)
    splash.set_stage("config")
    splash.set_stage("config")
    splash.set_status("读取配置")
    splash.set_status("读取配置")
    splash.set_progress(-5)
    splash.set_progress(0)
    splash.set_progress(150)
    splash.set_progress(None)
    with pytest.raises(ValueError):
        splash.set_progress(float("nan"))
    assert stage == ["config"]
    assert status == ["读取配置"]
    assert progress == [0.0, 100.0, None]


def test_first_frame_image_and_custom_background(qtbot):
    """首帧正确显示已准备好的 QImage 和两侧底色。"""
    image = QImage(20, 20, QImage.Format.Format_RGB32)
    image.fill(QColor("red"))
    splash = SplashScreen(size=(240, 120), first_frame=image, background="#0044AA")
    qtbot.addWidget(splash)
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    frame = splash.grab().toImage()
    dpr = frame.devicePixelRatio()
    assert frame.pixelColor(round(120 * dpr), round(60 * dpr)) == QColor("red")
    assert frame.pixelColor(round(25 * dpr), round(60 * dpr)) == QColor("#0044AA")


def test_brand_entrance_is_disabled_by_default(qtbot):
    """默认首帧即呈现完整品牌内容，跳过动画时仍发出入场完成信号。"""
    logo = QImage(32, 32, QImage.Format.Format_RGB32)
    logo.fill(QColor("blue"))
    splash = SplashScreen(logo=logo, title="HeroSideUI", subtitle="Subtitle", logo_glow=False)
    qtbot.addWidget(splash)
    first_frame_progress = []
    splash.first_frame_ready.connect(
        lambda: first_frame_progress.append(splash._startup._entrance_progress)
    )
    with qtbot.waitSignal(splash.entrance_finished, timeout=3000):
        splash.show()
    assert first_frame_progress == [1.0]
    assert splash._startup._entrance_animation is None


@pytest.mark.parametrize(
    ("animate_logo", "animate_text"), [(True, True), (False, True), (True, False)]
)
def test_brand_motion_respects_independent_switches(qtbot, monkeypatch, animate_logo, animate_text):
    """标志保留中心点，标题区向上移动，两项开关互相独立。"""
    logo = QImage(32, 32, QImage.Format.Format_RGB32)
    logo.fill(QColor("blue"))
    splash = SplashScreen(
        logo=logo,
        title="HeroSideUI",
        subtitle="Subtitle",
        animate_logo=animate_logo,
        animate_text=animate_text,
        entrance_duration=1200,
        logo_glow=False,
    )
    qtbot.addWidget(splash)
    startup = splash._startup
    frames = []
    measured = {}
    paint_image = startup._draw_image
    paint_text = startup._draw_text

    def draw_image(painter, image, bounds, fit):
        """记录标志的区域和不透明度。

        Args:
            painter: 当前画笔。
            image: 品牌图。
            bounds: 品牌图绘制区域。
            fit: 图像适配模式。
        """
        measured["logo"] = (bounds.width(), bounds.center(), painter.opacity())
        paint_image(painter, image, bounds, fit)

    def draw_text(painter, text, font, top, height):
        """记录主标题和副标题的纵坐标。

        Args:
            painter: 当前画笔。
            text: 要绘制的文字。
            font: 当前字体。
            top: 文字区域的顶部坐标。
            height: 文字区域的高度。
        """
        measured[text] = top
        paint_text(painter, text, font, top, height)

    def capture():
        """捕获当前阶段的品牌绘制参数。"""
        splash.grab()
        frames.append(measured.copy())

    monkeypatch.setattr(startup, "_draw_image", draw_image)
    monkeypatch.setattr(startup, "_draw_text", draw_text)
    splash.first_frame_ready.connect(capture)
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: startup._entrance_animation is not None)
    animation = startup._entrance_animation
    animation.pause()
    animation.setCurrentTime(60)
    capture()
    animation.setCurrentTime(1200)
    capture()
    first, middle, final = frames
    widths, centers, opacity = zip(*(frame["logo"] for frame in frames), strict=True)
    assert centers[0] == centers[1] == centers[2]
    if animate_logo:
        assert widths[0] < widths[1] < widths[2] == 62
        assert opacity[0] < opacity[1] < opacity[2] == 1.0
    else:
        assert widths == (62, 62, 62)
        assert opacity == (1.0, 1.0, 1.0)
    for label in ("HeroSideUI", "Subtitle"):
        if animate_text:
            assert first[label] > middle[label] > final[label]
        else:
            assert first[label] == middle[label] == final[label]


def test_first_motion_is_painted_before_preparing_logo_glow(qtbot, monkeypatch):
    """第一帧位移提交后再生成背光，避免入场起步被模糊计算挡住。"""
    logo = QImage(32, 32, QImage.Format.Format_RGB32)
    logo.fill(QColor("blue"))
    splash = SplashScreen(logo=logo, title="HeroSideUI", subtitle="Subtitle", animate_logo=True)
    qtbot.addWidget(splash)
    startup = splash._startup
    events = []
    draw = startup._draw_brand
    prepare = startup._prepare_glow

    def record_draw(painter):
        """记录品牌帧真正完成绘制时的进度。

        Args:
            painter: 当前绘制器。
        """
        draw(painter)
        events.append(("frame", startup._entrance_progress))

    def record_prepare():
        """记录开始生成背光的顺序。"""
        events.append(("glow", startup._entrance_progress))
        prepare()

    monkeypatch.setattr(startup, "_draw_brand", record_draw)
    monkeypatch.setattr(startup, "_prepare_glow", record_prepare)
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: startup._glow is not None)
    first_motion = next(
        index for index, (event, progress) in enumerate(events) if event == "frame" and progress > 0
    )
    glow = next(index for index, (event, _) in enumerate(events) if event == "glow")
    assert first_motion < glow
    assert events[0] == ("frame", 0.0)


@pytest.mark.parametrize("logo_glow", [True, False])
def test_logo_glow_is_cached_after_first_frame(qtbot, logo_glow):
    """背光在首帧之后才生成，静态背光可与动画开关独立使用。"""
    logo = QImage(48, 48, QImage.Format.Format_RGB32)
    logo.fill(QColor("#a47a68"))
    splash = SplashScreen(logo=logo, logo_glow=logo_glow, disable_animation=True)
    qtbot.addWidget(splash)
    first_frame_glow = []
    splash.first_frame_ready.connect(lambda: first_frame_glow.append(splash._startup._glow))
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: splash._mounted)
    glow = splash._startup._glow
    assert first_frame_glow == [None]
    assert splash._startup._entrance_animation is None
    if not logo_glow:
        assert glow is None
        return
    image = glow.toImage()
    outer_halo = image.pixelColor(34, image.height() // 2)
    assert 0 < outer_halo.alpha() < 255
    assert outer_halo.red() - outer_halo.green() > 42
    assert image.pixelColor(0, 0).alpha() == 0
    splash.grab()
    assert splash._startup._glow is glow


def test_enabled_entrance_settles_before_progress_is_created(qtbot):
    """先播放 250 ms 品牌入场，再构造延迟的进度控件。"""
    splash = SplashScreen(title="HeroSideUI", show_progress=True, animate_text=True)
    qtbot.addWidget(splash)
    states = []
    splash.entrance_finished.connect(
        lambda: states.append((splash._startup._entrance_progress, splash._startup._progress))
    )
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: splash._startup._entrance_animation is not None)
    animation = splash._startup._entrance_animation
    assert animation.duration() == 250
    assert splash._startup._progress is None
    with qtbot.waitSignal(splash.entrance_finished, timeout=1000):
        animation.setCurrentTime(animation.duration())
    assert states == [(1.0, None)]
    assert splash._startup._progress is not None


@pytest.mark.parametrize(
    ("options", "duration", "ready_in_show"),
    [
        pytest.param({}, 600, True, id="preview-ready-during-show"),
        pytest.param({"transition_duration": 250}, 250, False, id="native-preview-notification"),
        pytest.param({"disable_animation": True}, None, False, id="animation-disabled"),
        pytest.param({"transition": "none"}, None, False, id="direct-handoff"),
    ],
)
def test_finish_uses_configured_geometry_and_emits_once(
    qtbot, monkeypatch, options, duration, ready_in_show
):
    """扩张跟随主窗口最终尺寸，关闭动画时直接交接。"""
    from hero_side_ui.components.splash_screen._transition import Expansion

    splash = SplashScreen(
        transition_scale=0.84,
        blur_radius=4,
        **options,
    )
    main = QWidget()
    main.setWindowFlag(main.windowFlags().FramelessWindowHint)
    main.setGeometry(QRect(35, 45, 600, 380))
    qtbot.addWidget(splash)
    qtbot.addWidget(main)
    events = []
    native_calls = []
    frameless_windows = []
    start_expansion = splash._start_expansion
    show_expansion = Expansion.show

    def suspend(widget):
        """记录系统显窗动画何时暂停与恢复。

        Args:
            widget: 即将显示的主窗口。

        Returns:
            用于标记系统动画已经恢复的函数。
        """
        role = "main" if widget is main else "cover"
        native_calls.append(("suspend", role, widget.isVisible()))
        return lambda: native_calls.append(("resume", role, widget.isVisible()))

    def record_cover_show(cover):
        """在转场窗口进入显示事件时记录源画面状态。

        Args:
            cover: 刚进入显示事件的转场窗口。
        """
        frameless_windows.append(
            (cover, splash.geometry(), splash.windowOpacity(), splash._startup.isVisible())
        )

    def show_with_ready_frame(cover):
        """让首帧信号在显示请求返回前到达，复现 Cocoa 的顺序。

        Args:
            cover: 准备显示的转场窗口。
        """
        with qtbot.waitSignal(cover.first_frame_ready, timeout=3000):
            show_expansion(cover)

    def start_paused():
        """停在扩张起点，让测试逐帧控制动画。"""
        start_expansion()
        if splash._transition_animation is not None:
            splash._transition_animation.pause()

    if ready_in_show:
        monkeypatch.setattr(Expansion, "show", show_with_ready_frame)
    monkeypatch.setattr(splash, "_start_expansion", start_paused)
    monkeypatch.setattr(native_frame, "suspend_native_window_transitions", suspend)
    monkeypatch.setattr(
        "hero_side_ui.components.splash_screen._transition.suppress_native_frame",
        record_cover_show,
    )
    splash.handoff_started.connect(lambda widget: events.append(("handoff", widget.isVisible())))
    splash.closed.connect(lambda reason: events.append(("closed", reason)))
    expected = main.geometry()
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: splash._mounted)
    start = splash.geometry()
    with qtbot.waitSignal(splash.closed, timeout=4000) as closed:
        splash.finish(main)
        splash.finish(main)
        if duration is not None:
            assert splash.geometry() == start
            cover = splash._expansion
            assert cover is not None
            assert frameless_windows == [(cover, start, 1.0, True)]
            qtbot.waitUntil(lambda: splash._transition_animation is not None)
            animation = splash._transition_animation
            assert animation.duration() == duration
            assert cover.isVisible() and not splash.isVisible()
            assert not splash._handoff_timer.isActive()
            surface = start.united(expected)
            assert cover.geometry() == surface
            for frame_time in (75, 100, 150):
                animation.setCurrentTime(frame_time)
                assert start.width() < cover.outline().width() < expected.width()
                assert splash.geometry() == start
                assert cover.geometry() == surface
            assert not main.isVisible()
            animation.resume()
            animation.setCurrentTime(duration)
    assert closed.args == ["finished"]
    assert events == [("handoff", True), ("closed", "finished")]
    assert not splash.isVisible()
    assert main.isVisible()
    assert main.geometry() == expected
    if duration is None:
        assert native_calls == []
        assert frameless_windows == []
    else:
        qtbot.waitUntil(lambda: len(native_calls) == 3)
        assert native_calls == [
            ("suspend", "main", False),
            ("suspend", "cover", False),
            ("resume", "main", True),
        ]


def test_failed_factory_can_be_replaced_and_close_reports_failure(qtbot):
    """失败保持窗口可见，使应用能挂载自己的错误界面。"""

    def broken(_splash):
        """模拟品牌内容构建失败。

        Args:
            _splash: 正在启动的窗口。

        Raises:
            RuntimeError: 示例失败。
        """
        raise RuntimeError("无法读取配置")

    splash = SplashScreen(content_factory=broken)
    qtbot.addWidget(splash)
    with qtbot.waitSignal(splash.failed, timeout=3000) as failed:
        splash.show()
    assert failed.args == ["无法读取配置"]
    assert splash.isVisible()
    with qtbot.waitSignal(splash.content_ready, timeout=1000):
        splash.set_content(QLabel("启动失败"))
    with qtbot.waitSignal(splash.closed, timeout=1000) as closed:
        splash.close()
    assert closed.args == ["failed"]


def test_failure_interrupts_expansion_and_allows_retry(qtbot):
    """中断退场恢复启动矩形，随后可以正常交接。"""
    splash = SplashScreen(transition="expand", transition_duration=500, blur_radius=0)
    main = QWidget()
    main.resize(640, 390)
    qtbot.addWidget(splash)
    qtbot.addWidget(main)
    with qtbot.waitSignal(splash.first_frame_ready, timeout=3000):
        splash.show()
    qtbot.waitUntil(lambda: splash._mounted)
    original = splash.geometry()
    splash.finish(main)
    qtbot.waitUntil(lambda: splash._transition_animation is not None)
    animation = splash._transition_animation
    assert animation is not None
    animation.setCurrentTime(150)
    assert splash._expansion.outline().width() > original.width()
    with qtbot.waitSignal(splash.failed, timeout=1000):
        splash.fail("启动被中断")
    assert splash.geometry() == original
    assert splash.isVisible()
    assert not main.isVisible()
    with qtbot.waitSignal(splash.closed, timeout=3000) as closed:
        splash.finish(main, transition="none")
    assert closed.args == ["finished"]
