"""演示通过启动画面加载并进入 HeroSideUI 组件展厅。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING

from PySide6.QtCore import QEasingCurve, QObject, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

if TYPE_CHECKING:
    from splash_screen._catalog import ComponentEntry

    from hero_side_ui import SplashScreen, Window

_EXAMPLES = Path(__file__).resolve().parents[1]
_CATALOG = Path(__file__).with_name("catalog.json").resolve()
_DEMO_PROGRESS_MS = 5000
if str(_EXAMPLES) not in sys.path:
    sys.path.insert(0, str(_EXAMPLES))


def _brand_logo() -> QImage:
    """绘制示例品牌标志。

    Returns:
        无文件或网络依赖的位图。
    """
    logo = QImage(124, 124, QImage.Format.Format_ARGB32_Premultiplied)
    logo.setDevicePixelRatio(2.0)
    logo.fill(Qt.GlobalColor.transparent)
    with QPainter(logo) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#006FEE"))
        painter.drawRoundedRect(QRectF(0, 0, 62, 62), 16, 16)
        # 标志只用矢量几何，生成首帧素材时无需初始化文字引擎。
        painter.fillRect(QRectF(20, 18, 6, 26), Qt.GlobalColor.white)
        painter.fillRect(QRectF(36, 18, 6, 26), Qt.GlobalColor.white)
        painter.fillRect(QRectF(26, 28, 10, 5), Qt.GlobalColor.white)
    return logo


def _brand_frame(logo: QImage) -> QImage:
    """生成自定义画面接管前的整张品牌图。

    Args:
        logo: 已准备好的示例标志。

    Returns:
        可直接交给首帧绘制的透明图像。
    """
    frame = QImage(480, 280, QImage.Format.Format_ARGB32_Premultiplied)
    frame.fill(Qt.GlobalColor.transparent)
    with QPainter(frame) as painter:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(QRectF(38, 36, 45, 45), logo, QRectF(logo.rect()))
        font = painter.font()
        font.setPixelSize(23)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#2B83EE"))
        painter.drawText(QRectF(38, 95, 404, 43), Qt.AlignmentFlag.AlignLeft, "HeroSideUI")
    return frame


def _branded_content(splash: SplashScreen, *, close_label: str = "返回展厅") -> QWidget:
    """把启动信号绑定到完全由应用布置的界面。

    Args:
        splash: 当前启动窗口。
        close_label: 发生错误时关闭启动画面的操作文案。

    Returns:
        使用库内控件组成的整窗内容。
    """
    from hero_side_ui import Button, Progress, Text

    panel = QWidget()
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(32, 26, 32, 28)
    layout.setSpacing(8)
    layout.addWidget(Text("HeroSideUI", size="lg", weight="bold"))
    stage = Text(splash.stage(), size="sm", color="primary")
    layout.addWidget(stage)
    layout.addStretch(1)
    status = Text(splash.status(), size="md")
    status.setWordWrap(True)
    layout.addWidget(status)
    progress = Progress(size="sm", show_value_label=True, disable_animation=True)
    layout.addWidget(progress)
    close = Button(close_label, size="sm", variant="flat")
    close.clicked.connect(splash.close)
    close.hide()
    layout.addWidget(close)

    def set_progress(value: float | None) -> None:
        """用可读取状态同步自定义进度条。

        Args:
            value: 当前阶段的实际进度。
        """
        if value is None:
            progress.set_is_indeterminate(True)
        else:
            progress.set_value(value)
            progress.set_is_indeterminate(False)

    def show_failure(message: str) -> None:
        """在自定义内容里提供失败说明和返回入口。

        Args:
            message: 失败原因。
        """
        status.setText(message)
        progress.hide()
        close.show()

    splash.stage_changed.connect(stage.setText)
    splash.status_changed.connect(status.setText)
    splash.progress_changed.connect(set_progress)
    splash.failed.connect(show_failure)
    set_progress(splash.progress())
    return panel


class LaunchDemo(QObject):
    """管理启动画面、后台加载和可复用的展厅窗口。"""

    def __init__(
        self,
        app: QApplication,
        *,
        animate: bool = True,
        duration_ms: int | None = None,
        animate_logo: bool = False,
        animate_text: bool = False,
        logo_glow: bool = True,
    ):
        """记录应用和已经创建的主窗口。

        Args:
            app: 当前 QApplication。
            animate: 初始是否启用窗口放大转场。
            duration_ms: 转场时长，省略时使用组件默认值。
            animate_logo: 是否播放 Logo 缩放淡入。
            animate_text: 是否播放标题区上浮。
            logo_glow: 是否绘制 Logo 背光。
        """
        super().__init__(app)
        self._app = app
        self._window: Window | None = None
        self._splash: SplashScreen | None = None
        self._provider_ready = False
        self._animate = animate
        self._duration_ms = duration_ms
        self._animate_logo = animate_logo
        self._animate_text = animate_text
        self._logo_glow = logo_glow

    def start(self, *, custom: bool = False, failure: bool = False) -> None:
        """播放一次默认或整窗自定义启动流程。

        Args:
            custom: 使用自定义 QWidget 内容。
            failure: 演示应用报告启动失败。
        """
        from hero_side_ui import SplashScreen

        if self._splash is not None:
            return
        custom = custom or failure
        logo = _brand_logo()
        timing = {} if self._duration_ms is None else {"transition_duration": self._duration_ms}

        def custom_content(screen: SplashScreen) -> QWidget:
            """在首帧之后初始化自定义品牌控件。

            Args:
                screen: 请求挂载内容的启动画面。

            Returns:
                绑定到启动信号的自定义界面。
            """
            self._setup_provider()
            return _branded_content(screen)

        splash = SplashScreen(
            title="HeroSideUI",
            subtitle="PySide6 桌面组件库",
            logo=logo,
            animate_logo=self._animate_logo,
            animate_text=self._animate_text,
            logo_glow=self._logo_glow,
            first_frame=_brand_frame(logo) if custom else None,
            show_status=True,
            show_progress=True,
            content_mode="custom" if custom else "default",
            content_factory=custom_content if custom else None,
            transition="expand" if self._animate else "none",
            transition_scale=0.9,
            blur_radius=8,
            **timing,
        )
        self._splash = splash
        progress_started = 0.0
        progress_finished = False
        progress_easing = QEasingCurve(QEasingCurve.Type.OutQuad)
        progress_timer = QTimer(splash)
        progress_timer.setTimerType(Qt.TimerType.PreciseTimer)
        progress_timer.setInterval(16)

        def first() -> None:
            """在首帧之后更新启动阶段。"""
            if self._window is not None:
                self._window.hide()
                splash.set_stage("恢复组件展厅")
                splash.set_status("正在恢复上次的浏览状态")
            else:
                splash.set_stage("读取组件目录")
                splash.set_status("正在读取组件名称与示例入口")
            splash.set_progress(0)

        def advance_progress() -> None:
            """按实际经过的时间更新进度，主窗口未就绪时保留最后一段。"""
            nonlocal progress_finished
            fraction = min(1.0, (perf_counter() - progress_started) * 1000 / _DEMO_PROGRESS_MS)
            value = round(progress_easing.valueForProgress(fraction) * 100)
            limit = 100 if self._window is not None else 95
            splash.set_progress(min(value, limit))
            if fraction >= 1.0:
                progress_timer.stop()
                progress_finished = True
                complete()

        def start_loading() -> None:
            """播放演示进度，同时加载目录或复用已有展厅。"""
            nonlocal progress_started
            if self._splash is not splash or not splash.isVisible():
                return
            self._setup_provider()
            progress_started = perf_counter()
            progress_timer.start()
            if self._window is not None:
                return
            from splash_screen._catalog import CatalogLoader

            loader = CatalogLoader(_CATALOG, self)
            self._app.aboutToQuit.connect(loader.wait)

            def catalog_ready() -> None:
                """在 GUI 线程接收目录数据，再构建主窗口。"""
                loader.deleteLater()
                if self._splash is not splash or not splash.isVisible():
                    return
                if loader.error is not None:
                    report_error(loader.error)
                    return
                splash.set_stage("准备组件展厅")
                splash.set_status(f"正在布置 {len(loader.entries)} 个组件入口")
                try:
                    self._window = self._build_window(
                        loader.entries, splash.screen().availableGeometry().size()
                    )
                except Exception as error:
                    report_error(str(error) or type(error).__name__)
                    return
                splash.set_status("正在准备进入组件展厅")
                complete()

            loader.finished.connect(catalog_ready, Qt.ConnectionType.QueuedConnection)
            loader.start()

        def complete() -> None:
            """进度和主窗口都就绪时，呈现演示结果。"""
            if not progress_finished or self._window is None or not splash.isVisible():
                return
            if failure:
                splash.fail("示例错误：无法打开应用配置")
                return
            splash.set_stage("展厅就绪")
            splash.set_status("正在打开组件展厅")
            splash.set_progress(100)
            splash.finish(self._window)

        def report_error(message: str) -> None:
            """展示真实的读取异常，并允许关闭启动 Demo。

            Args:
                message: 文件读取或主界面初始化的错误说明。
            """
            progress_timer.stop()
            splash.set_content(_branded_content(splash, close_label="关闭示例"))
            splash.fail(f"组件展厅加载失败：{message}")

        def closed(reason: str) -> None:
            """释放当前会话，失败场景结束后显示已经准备好的主窗口。

            Args:
                reason: 启动画面的关闭原因。
            """
            progress_timer.stop()
            self._splash = None
            splash.deleteLater()
            if reason == "finished":
                return
            if self._window is not None:
                self._window.show()
            else:
                self._app.quit()

        splash.first_frame_ready.connect(first)
        splash.entrance_finished.connect(start_loading)
        splash.closed.connect(closed)
        progress_timer.timeout.connect(advance_progress)
        splash.show()

    def _setup_provider(self) -> None:
        """首帧之后初始化应用级主题和输入行为。"""
        if self._provider_ready:
            return
        from hero_side_ui import HeroSideUIProvider

        HeroSideUIProvider.setup(self._app)
        self._provider_ready = True

    def _build_window(self, entries: tuple[ComponentEntry, ...], screen_size: QSize) -> Window:
        """构造转场要打开的组件展厅。

        Args:
            entries: 后台读入的组件目录。
            screen_size: 启动画面所在屏幕的可用大小。

        Returns:
            已准备好但尚未显示的 Window。
        """
        from splash_screen._gallery import ComponentGallery

        from hero_side_ui import Window

        window = Window(
            width=min(1040, screen_size.width()),
            height=min(720, screen_size.height()),
        )
        window.setWindowTitle("HeroSideUI 组件展厅")
        window.set_content(
            ComponentGallery(
                entries, replay=self.start, animate=self._animate, set_animation=self._set_animation
            )
        )
        return window

    def _set_animation(self, enabled: bool) -> None:
        """控制接下来启动时是否播放放大转场。

        Args:
            enabled: 是否启用窗口扩张动画。
        """
        self._animate = enabled


def _measure_first_frame(app: QApplication) -> None:
    """在每个新进程里统计组件导入到首绘的耗时。

    Args:
        app: 已创建的 QApplication。
    """
    started = perf_counter()
    from hero_side_ui import SplashScreen

    splash = SplashScreen(
        title="HeroSideUI",
        subtitle="PySide6 桌面组件库",
        logo=_brand_logo(),
        show_status=True,
        show_progress=True,
    )

    def first() -> None:
        """输出首帧时间并退出测量窗口。"""
        elapsed = (perf_counter() - started) * 1000
        print(f"{elapsed:.2f} ms", flush=True)
        app.exit(0 if elapsed <= 100 else 2)

    splash.first_frame_ready.connect(first)
    QTimer.singleShot(5000, splash, lambda: app.exit(1))
    splash.show()
    app._splash_measurement = splash


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """读取启动场景和动画选项。

    Args:
        argv: 要解析的参数列表，省略时读取进程参数。

    Returns:
        选定的启动场景、布局和动画配置。
    """
    parser = argparse.ArgumentParser(description="从启动画面进入 HeroSideUI 组件展厅。")
    scenario = parser.add_mutually_exclusive_group()
    scenario.add_argument(
        "--success",
        dest="mode",
        action="store_const",
        const="success",
        help="启动成功并进入组件展厅（默认）",
    )
    scenario.add_argument(
        "--failure", dest="mode", action="store_const", const="failure", help="显示自定义失败画面"
    )
    scenario.add_argument(
        "--measure-first-frame",
        dest="mode",
        action="store_const",
        const="measure",
        help="测量首帧后退出",
    )
    parser.set_defaults(mode="success")
    parser.add_argument("--custom", action="store_true", help="使用整窗自定义布局")
    parser.add_argument("--no-animation", action="store_true", help="关闭窗口放大转场")
    parser.add_argument(
        "--logo-entrance",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="启用或关闭 Logo 缩放淡入（默认关闭）",
    )
    parser.add_argument(
        "--text-entrance",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="启用或关闭标题区上浮（默认关闭）",
    )
    parser.add_argument("--no-logo-glow", action="store_true", help="关闭 Logo 背光")
    parser.add_argument("--duration-ms", type=int, metavar="MS", help="转场时长，单位为毫秒")
    args = parser.parse_args(argv)
    if args.duration_ms is not None and not 0 <= args.duration_ms <= 2_147_483_647:
        parser.error("--duration-ms 必须是 0 到 2147483647 之间的整数")
    return args


def main() -> int:
    """运行选定的首次启动场景或测量首帧。

    Returns:
        Qt 事件循环的退出码。
    """
    args = _parse_args()
    app = QApplication(sys.argv[:1])
    if args.mode == "measure":
        _measure_first_frame(app)
    else:
        demo = LaunchDemo(
            app,
            animate=not args.no_animation,
            duration_ms=args.duration_ms,
            animate_logo=args.logo_entrance,
            animate_text=args.text_entrance,
            logo_glow=not args.no_logo_glow,
        )
        demo.start(custom=args.custom, failure=args.mode == "failure")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
