"""展示图片逐张浏览和包含操作控件的卡片轮播。"""

import sys
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtCore import QSignalBlocker, QSize, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Body,
    Button,
    Card,
    CardBody,
    Carousel,
    CarouselTransitionFrame,
    FlowLayout,
    HeroSideUIProvider,
    Image,
    NumberInput,
    Select,
    Switch,
    Tabs,
    Text,
    ThemeSwitcher,
    Title,
    Window,
)
from hero_side_ui._shared.images.loader import ImageLoader
from hero_side_ui._shared.windows import QWIDGETSIZE_MAX

if TYPE_CHECKING:
    from collections.abc import Callable

_PHOTOS = ("高山湖畔", "山林晨雾", "砂岩峡谷", "海岸断崖")
_RANDOM_IMAGE = "https://uapis.cn/api/v1/random/image?category=acg&type=pc"
_TRANSITION_OPTIONS = (
    ("slide", "平移"),
    ("blur", "模糊"),
    ("scale", "缩放"),
    ("fade", "淡入淡出"),
    ("spring", "弹簧"),
    ("custom", "自定义"),
)
_TRANSITION_FIELDS = {
    "blur": ("blur_radius", "模糊深度", 14.0, 0.0, 32.0, 1.0),
    "scale": ("scale_factor", "缩放系数", 0.95, 0.01, 1.0, 0.05),
    "fade": ("fade_opacity", "最低不透明度", 0.0, 0.0, 1.0, 0.05),
    "spring": ("spring_strength", "弹簧强度", 1.0, 0.25, 2.0, 0.25),
}
_ARROW_POSITIONS = (
    ("horizontal_top", "水平上"),
    ("horizontal_center", "水平中"),
    ("horizontal_bottom", "水平下"),
    ("vertical_left", "垂直左"),
    ("vertical_center", "垂直中"),
    ("vertical_right", "垂直右"),
)
_CARDS = (
    ("设计评审", "浏览组件交互、颜色和可访问性结果。"),
    ("构建记录", "查看最近的构建状态与发布记录。"),
    ("文档索引", "找到按场景组织的指南、示例和 API 参考。"),
)


class _GalleryImage(Image):
    """跟随轮播翻页区域，以完整显示模式绘制照片。"""

    def __init__(self, source: QImage | QPixmap, disable_animation: bool) -> None:
        """创建允许 Qt 重新分配宽高的图片。

        Args:
            source: 图片素材。
            disable_animation: 是否关闭图片淡入。
        """
        super().__init__(
            src=source,
            width=520,
            height=292,
            radius="none",
            object_fit="cover",
            disable_animation=disable_animation,
        )
        # 两边均有初始尺寸，载入结束后仍由轮播视口分配实际宽高。
        self.setMinimumSize(0, 0)
        self.setMaximumSize(QWIDGETSIZE_MAX, QWIDGETSIZE_MAX)

    def sizeHint(self) -> QSize:
        """返回图库预览的建议尺寸。

        Returns:
            图库演示使用的建议尺寸。
        """
        return QSize(520, 292)


class _GalleryStage(QWidget):
    """让轮播视口与照片比例一致，四周留白留在视口外。"""

    def __init__(self, gallery: Carousel, photo_size: QSize) -> None:
        """保存照片比例并为轮播建立自适应的父容器。

        Args:
            gallery: 要居中展示的轮播。
            photo_size: 用于计算照片比例的尺寸。
        """
        super().__init__()
        self._gallery = gallery
        self._photo_size = photo_size
        gallery.setParent(self)
        gallery.show()
        self.setMinimumHeight(215)

    def sizeHint(self) -> QSize:
        """返回与图片页布局相配的参考尺寸。

        Returns:
            图库演示使用的建议尺寸。
        """
        return QSize(640, 330)

    def resizeEvent(self, event) -> None:
        """在可用空间中等比例放大照片，保持控件叠在画面上。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        size = self._photo_size.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        self._gallery.setGeometry(
            (self.width() - size.width()) // 2,
            (self.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )


class CarouselDemo(Window):
    """用同一个组件浏览图片和操作项目卡片。"""

    def __init__(self, *, disable_animation: bool = False) -> None:
        """创建图库和卡片轮播的两个演示页。

        Args:
            disable_animation: 是否关闭切页和图片等支持关闭的动画。
        """
        super().__init__(width=980, height=680, min_width=620, min_height=520)
        self.setWindowTitle("Carousel 轮播组件")
        self._disable_animation = disable_animation
        self._card_number = 0

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(Title("轮播预览", level=2, selectable=False), 1)
        self.transition = Select(
            items=[{"key": key, "label": label} for key, label in _TRANSITION_OPTIONS],
            label="切换动画",
            default_selected_keys=["slide"],
            disallow_empty_selection=True,
            size="sm",
            disable_animation=disable_animation,
        )
        self.transition.setFixedWidth(116)
        self.transition.selection_changed.connect(self._set_transition)
        header.addWidget(self.transition)
        self.transition_duration = NumberInput(
            label="时长 (ms)", value=300, min_value=0, max_value=3000, step=50, size="sm"
        )
        self.transition_duration.setFixedWidth(100)
        self.transition_duration.value_changed.connect(self._set_transition_duration)
        header.addWidget(self.transition_duration)
        self.transition_amount: NumberInput | None = None
        self._transition_inputs = {}
        for name, (_, label, default, minimum, maximum, step) in _TRANSITION_FIELDS.items():
            control = NumberInput(
                label=label,
                value=default,
                min_value=minimum,
                max_value=maximum,
                step=step,
                size="sm",
            )
            control.setFixedWidth(110)
            control.value_changed.connect(partial(self._set_transition_amount, name))
            control.hide()
            header.addWidget(control)
            self._transition_inputs[name] = control
        self.preview_transition = Button(
            "预览切换", size="sm", variant="flat", disable_animation=disable_animation
        )
        self.preview_transition.clicked.connect(self._preview_transition)
        header.addWidget(self.preview_transition)
        header.addWidget(ThemeSwitcher(size="sm"))
        layout.addLayout(header)

        self.tabs = Tabs(
            variant="underlined",
            color="primary",
            full_width=True,
            disable_animation=disable_animation,
        )
        self.tabs.add_tab("图片浏览", self._build_gallery(), key="gallery")
        self.tabs.add_tab("项目卡片", self._build_cards(), key="cards")
        layout.addWidget(self.tabs, 1)
        self.set_content(page)

    @staticmethod
    def _custom_transition(t: float) -> CarouselTransitionFrame:
        """演示用自定义曲线同时控制位移、缩放和透明度。

        Args:
            t: 从 0 到 1 的归一化时间进度。

        Returns:
            同时变化位移、缩放与透明度的画面。
        """
        return CarouselTransitionFrame(
            t * t * (3 - 2 * t),
            scale=1 - 0.32 * t * (1 - t),
            outgoing_opacity=1 - 0.45 * t,
            incoming_opacity=0.55 + 0.45 * t,
        )

    def _set_transition(self, name: str) -> None:
        """让两个示例页使用同一组切换参数。

        Args:
            name: 动画下拉框中选中的效果名。
        """
        transition = self._custom_transition if name == "custom" else name
        self.gallery.set_transition(transition)
        self.cards.set_transition(transition)
        if self.transition_amount is not None:
            self.transition_amount.hide()
        self.transition_amount = self._transition_inputs.get(name)
        if self.transition_amount is not None:
            self.transition_amount.show()

    def _set_transition_amount(self, name: str, value: float | None) -> None:
        """保留每种效果各自的数值，并在两个示例页复用。

        Args:
            name: 要调整参数的效果名。
            value: 数值输入框的值，空输入用 None 表示。
        """
        parameter, _, _, minimum, maximum, _ = _TRANSITION_FIELDS[name]
        if value is not None and minimum <= value <= maximum:
            self.gallery.set_transition_options(**{parameter: value})
            self.cards.set_transition_options(**{parameter: value})

    def _set_transition_duration(self, value: float | None) -> None:
        """应用有效的毫秒值，编辑空值时保留前次设置。

        Args:
            value: 毫秒输入值，空输入用 None 表示。
        """
        if value is not None and 0 <= value <= 3000:
            duration = round(value)
            self.gallery.set_transition_duration(duration)
            self.cards.set_transition_duration(duration)

    def _preview_transition(self) -> None:
        """在当前示例页切换一页，非循环末尾改为返回上一页。"""
        carousel = self.cards if self.tabs.current_key() == "cards" else self.gallery
        if not carousel.go_next():
            carousel.go_previous()

    @staticmethod
    def _photos() -> list[QImage]:
        """从随示例保存的拼图中读取四张独立图片。

        Returns:
            从本地拼图切出的四张图片。

        Raises:
            FileNotFoundError: 本地拼图无法读取。
        """
        path = Path(__file__).with_name("gallery.jpg")
        sheet = QImage(str(path))
        if sheet.isNull():
            raise FileNotFoundError(f"无法读取轮播示例素材：{path}")
        width, height = sheet.width() // 2, sheet.height() // 2
        return [
            sheet.copy(x * width, y * height, width, height) for y in range(2) for x in range(2)
        ]

    def _build_gallery(self) -> QWidget:
        """装配可点击缩略图、图片视口和当前图名。

        Returns:
            图片浏览标签的内容控件。
        """
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(8)

        self.photo_title = Text(_PHOTOS[0], weight="bold", selectable=False)
        self.photo_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        photos = self._photos()
        self.gallery = Carousel(
            radius="lg",
            loop=True,
            autoplay=True,
            show_playback_control=True,
            interval=6500,
            disable_animation=self._disable_animation,
        )
        self.gallery.index_changed.connect(self._update_photo_title)
        self.gallery_autoplay = self._autoplay_switch(self.gallery, selected=True)
        self.gallery_counter = Switch("页码", size="sm", disable_animation=self._disable_animation)
        self.gallery_counter.selected_changed.connect(
            lambda enabled: self.gallery.set_indicator("counter" if enabled else "dots")
        )
        self.add_photo = self._photo_button("+", "从 Uapi 添加图片", self._request_photo)
        self.remove_photo = self._photo_button("−", "移除当前图片", self._remove_photo)
        self.photo_status = Text(size="sm", selectable=False)
        self.photo_status.hide()

        heading = QHBoxLayout()
        heading.addWidget(self.add_photo)
        heading.addWidget(self.remove_photo)
        side_width = (
            self.gallery_autoplay.sizeHint().width() + self.gallery_counter.sizeHint().width()
        )
        heading.addSpacing(max(0, side_width - self.add_photo.width() - self.remove_photo.width()))
        heading.addWidget(self.photo_title, 1)
        heading.addWidget(self.gallery_counter)
        heading.addWidget(self.gallery_autoplay)
        layout.addLayout(heading)
        layout.addWidget(self.photo_status)
        layout.addWidget(_GalleryStage(self.gallery, photos[0].size()), 1)

        options = FlowLayout(h_spacing=10, v_spacing=6, justify="center")
        self.gallery_playback = self._navigation_switch("播放按钮", selected=True)
        self.gallery_playback.selected_changed.connect(self.gallery.set_show_playback_control)
        options.addWidget(self.gallery_playback)
        self.gallery_arrows = self._navigation_switch("显示箭头", selected=True)
        self.gallery_arrows.selected_changed.connect(self.gallery.set_show_controls)
        options.addWidget(self.gallery_arrows)
        self.gallery_controls_position = self._position_select(vertical=False)
        self.gallery_controls_position.selection_changed.connect(self.gallery.set_controls_position)
        options.addWidget(self.gallery_controls_position)
        layout.addLayout(options)

        self._photo_strip = FlowLayout(h_spacing=8, v_spacing=6, justify="center")
        layout.addLayout(self._photo_strip)
        self.thumbnails = []
        self._photo_titles: list[str] = []
        self._photo_number = 0
        self._photo_loading = False
        self._photo_loader = ImageLoader(self)
        self._photo_loader.loaded.connect(self._photo_loaded)
        self._photo_loader.failed.connect(self._photo_failed)
        self._photo_timeout = QTimer(self, singleShot=True, interval=12000)
        self._photo_timeout.timeout.connect(self._photo_timed_out)
        for title, photo in zip(_PHOTOS, photos, strict=True):
            self._append_photo(title, photo)
        return page

    def _photo_button(self, text: str, name: str, callback: "Callable[[], None]") -> Button:
        """创建图片增删按钮。

        Args:
            text: 按钮上显示的符号。
            name: 无障碍名称与悬停提示。
            callback: 点击按钮时执行的操作。

        Returns:
            带有提示和无障碍名称的图标按钮。
        """
        button = Button(
            text,
            variant="flat",
            color="default",
            size="sm",
            icon_only=True,
            disable_animation=self._disable_animation,
        )
        button.setAccessibleName(name)
        button.setToolTip(name)
        button.clicked.connect(callback)
        return button

    def _append_photo(self, title: str, photo: QImage | QPixmap) -> None:
        """用同一份解码图像填入轮播页和缩略图。

        Args:
            title: 图片的显示名称。
            photo: 本地图片或已经从网络加载的图片。
        """
        thumbnail = Card(is_pressable=True, is_hoverable=True, radius="md", shadow="none")
        thumbnail.setAccessibleName(f"查看{title}")
        body = CardBody()
        body.layout().addWidget(
            Image(
                src=photo,
                width=112,
                height=63,
                radius="sm",
                object_fit="contain",
                disable_animation=self._disable_animation,
            )
        )
        body.layout().addWidget(Text(title, size="sm", selectable=False))
        thumbnail.add_body(body)
        thumbnail.pressed.connect(partial(self._select_photo, thumbnail))
        self._photo_strip.addWidget(thumbnail)
        self.thumbnails.append(thumbnail)
        self._photo_titles.append(title)
        self.gallery.add_slide(_GalleryImage(photo, self._disable_animation))

    def _select_photo(self, thumbnail: Card) -> None:
        """按当前缩略图顺序查找页码，删除前面的图后也能正确跳转。

        Args:
            thumbnail: 用户点击的缩略图卡片。
        """
        self.gallery.set_current_index(self.thumbnails.index(thumbnail))

    def _update_photo_title(self, index: int) -> None:
        """同步当前图名和空图库状态。

        Args:
            index: 当前页索引，无图片时为 −1。
        """
        self.photo_title.setText(self._photo_titles[index] if index >= 0 else "暂无图片")
        self.remove_photo.set_is_disabled(index < 0)

    def _request_photo(self) -> None:
        """通过公共节流队列发送一次请求，避免连续点击重复提交。"""
        if self._photo_loading:
            return
        self._photo_loading = True
        self.add_photo.set_is_disabled(True)
        self.photo_status.setText("正在获取随机图片…")
        self.photo_status.show()
        self._photo_timeout.start()
        self._photo_loader.load(_RANDOM_IMAGE)

    def _finish_photo_request(self) -> bool:
        """结束图片请求并恢复添加按钮。

        Returns:
            请求仍在进行且已完成清理时返回 True。
        """
        if not self._photo_loading:
            return False
        self._photo_loading = False
        self._photo_timeout.stop()
        self.add_photo.set_is_disabled(False)
        return True

    def _photo_loaded(self, photo: QPixmap) -> None:
        """确认图片加载成功后追加并跳到新的一页。

        Args:
            photo: 从远程响应解码得到的图片。
        """
        if self._finish_photo_request():
            self.photo_status.hide()
            self._photo_number += 1
            self._append_photo(f"随机图片 {self._photo_number}", photo)
            self.gallery.set_current_index(self.gallery.count() - 1)

    def _photo_failed(self) -> None:
        """加载失败时给出可重试的状态。"""
        if self._finish_photo_request():
            self.photo_status.setText("图片获取失败，请重试")

    def _photo_timed_out(self) -> None:
        """服务器迟迟未应答时取消请求，恢复添加按钮。"""
        if self._finish_photo_request():
            self.photo_status.setText("图片请求超时，请重试")
            self._photo_loader.load(None)

    def _remove_photo(self) -> None:
        """同时移除当前页、对应缩略图与标题。"""
        index = self.gallery.current_index()
        if index < 0:
            return
        thumbnail = self.thumbnails.pop(index)
        self._photo_titles.pop(index)
        self._photo_strip.removeWidget(thumbnail)
        thumbnail.hide()
        thumbnail.deleteLater()
        page = self.gallery.take_slide(index)
        if page is not None:
            page.deleteLater()

    def closeEvent(self, event: QCloseEvent) -> None:
        """关闭窗口时取消正在等待的远程图片。

        Args:
            event: Qt 窗口关闭事件。
        """
        if self._finish_photo_request():
            self._photo_loader.load(None)
        super().closeEvent(event)

    def _build_cards(self) -> QWidget:
        """装配竖向卡片、动态页面和自动播放控制。

        Returns:
            卡片演示标签的内容控件。
        """
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(8)

        self.card_status = Text("点击卡片内的「查看说明」", size="sm", selectable=False)
        self.cards = Carousel(
            [self._make_card(title, description) for title, description in _CARDS],
            orientation="vertical",
            indicator="counter",
            interval=3000,
            disable_animation=self._disable_animation,
        )
        self.cards.setMinimumHeight(260)
        self.cards.index_changed.connect(self._sync_remove)
        layout.addWidget(self.cards, 1)

        settings = FlowLayout(h_spacing=10, v_spacing=6)
        layout.addLayout(settings)
        self.cards_autoplay = self._autoplay_switch(self.cards)
        settings.addWidget(self.cards_autoplay)
        self.cards_playback = self._navigation_switch("播放按钮")
        self._bind_card_navigation(self.cards_playback, self.cards.set_show_playback_control)
        settings.addWidget(self.cards_playback)
        self.add_page = self._action("添加卡片", self._add_card, settings)
        self.remove_page = self._action("移除当前卡片", self._remove_card, settings)
        self.show_wheel = self._action("查看轮盘", self._show_wheel, settings)
        self.loop = Switch("循环", size="sm", disable_animation=self._disable_animation)
        self.loop.selected_changed.connect(self.cards.set_loop)
        settings.addWidget(self.loop)
        self.arrows = self._navigation_switch("显示箭头", selected=True)
        self._bind_card_navigation(self.arrows, self.cards.set_show_controls)
        settings.addWidget(self.arrows)
        self.card_controls_position = self._position_select(vertical=True)
        self._bind_card_navigation(self.card_controls_position, self.cards.set_controls_position)
        settings.addWidget(self.card_controls_position)
        self.indicator = Select(
            items=[
                {"key": "counter", "label": "页码计数"},
                {"key": "dots", "label": "可点击圆点"},
                {"key": "none", "label": "隐藏"},
            ],
            label="指示器",
            default_selected_keys=["counter"],
            disallow_empty_selection=True,
            size="sm",
            disable_animation=self._disable_animation,
        )
        self.indicator.setFixedWidth(148)
        self._bind_card_navigation(self.indicator, self.cards.set_indicator)
        settings.addWidget(self.indicator)
        self.radius = Select(
            items=[{"key": radius, "label": radius} for radius in ("none", "sm", "md", "lg")],
            label="轮播圆角",
            default_selected_keys=["md"],
            disallow_empty_selection=True,
            size="sm",
            disable_animation=self._disable_animation,
        )
        self.radius.setFixedWidth(116)
        self.radius.selection_changed.connect(self.cards.set_radius)
        settings.addWidget(self.radius)
        layout.addWidget(self.card_status)
        return page

    def _autoplay_switch(self, carousel: Carousel, *, selected: bool = False) -> Switch:
        """创建只控制自动播放状态的开关。

        Args:
            carousel: 被开关控制的轮播。
            selected: 是否默认开启自动播放。

        Returns:
            与轮播自动播放状态双向同步的开关。
        """
        control = self._navigation_switch("自动播放", selected=selected)
        control.selected_changed.connect(carousel.set_autoplay)

        def sync(value: bool) -> None:
            """顶部按钮改变播放状态后更新开关。

            Args:
                value: 轮播当前是否启用自动播放。
            """
            with QSignalBlocker(control):
                control.set_is_selected(value)

        carousel.autoplay_changed.connect(sync)
        return control

    def _navigation_switch(self, label: str, *, selected: bool = False) -> Switch:
        """创建紧凑的导航设置开关。

        Args:
            label: 显示在开关旁的文字。
            selected: 是否默认开启。

        Returns:
            用演示尺寸创建的开关。
        """
        return Switch(
            label, is_selected=selected, size="sm", disable_animation=self._disable_animation
        )

    def _position_select(self, *, vertical: bool) -> Select:
        """按轮播方向列出可选的箭头排布。

        Args:
            vertical: 是否列出垂直轮播可用的附加位置。

        Returns:
            用于选择箭头位置的下拉框。
        """
        positions = _ARROW_POSITIONS if vertical else _ARROW_POSITIONS[:3]
        control = Select(
            items=[{"key": key, "label": label} for key, label in positions],
            label="箭头位置",
            default_selected_keys=["horizontal_center"],
            disallow_empty_selection=True,
            size="sm",
            disable_animation=self._disable_animation,
        )
        control.setFixedWidth(126)
        return control

    def _bind_card_navigation(self, control: Select | Switch, setter) -> None:
        """在 demo 中显示布局冲突，并恢复上次有效的值。

        Args:
            control: 用于编辑箭头、播放按钮或指示器的控件。
            setter: 更新轮播配置并在冲突时报错的函数。
        """
        if isinstance(control, Select):
            accepted = control.selected_key()
            restore = control.set_selected_key
            signal = control.selection_changed
        else:
            accepted = control.is_selected()
            restore = control.set_is_selected
            signal = control.selected_changed
        last_error = None

        def apply(value: str | bool) -> None:
            """保存有效设置，让冲突信息显示在卡片状态栏。

            Args:
                value: 配置控件提交的新值。
            """
            nonlocal accepted, last_error
            try:
                setter(value)
            except ValueError as error:
                with QSignalBlocker(control):
                    restore(accepted)
                last_error = str(error)
                self.card_status.setText(last_error)
                return
            accepted = value
            if self.card_status.text() == last_error:
                self.card_status.setText("")
            last_error = None

        signal.connect(apply)

    def _action(self, text: str, callback: "Callable[[], None]", layout: FlowLayout) -> Button:
        """在配置栏放入库内按钮并绑定动作。

        Args:
            text: 按钮文案。
            callback: 点击时调用的操作。
            layout: 接收按钮的布局。

        Returns:
            已经加入指定布局并绑定动作的按钮。
        """
        button = Button(text, variant="flat", size="sm", disable_animation=self._disable_animation)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def _make_card(self, title: str, description: str) -> Card:
        """创建可直接操作的卡片页面。

        Args:
            title: 页面标题。
            description: 点击按钮后显示的页面信息。

        Returns:
            带有标题和操作按钮的轮播卡片。
        """
        # 圆角由轮播视口统一裁切，卡片自身保留直角。
        card = Card(radius="none", shadow="none", full_width=True)
        body = CardBody()
        body.layout().setAlignment(Qt.AlignmentFlag(0))
        body.layout().setSpacing(10)
        body.layout().addWidget(Title(title, level=3, selectable=False))
        body.layout().addWidget(Body(description, selectable=False))
        action = Button(
            "查看说明", variant="flat", size="sm", disable_animation=self._disable_animation
        )
        action.clicked.connect(partial(self.card_status.setText, f"已查看 {title}"))
        body.layout().addWidget(action, alignment=Qt.AlignmentFlag.AlignLeft)
        body.layout().addStretch()
        card.add_body(body)
        return card

    def _add_card(self) -> None:
        """追加一张卡片并切到新页面。"""
        self._append_card()
        self.cards.set_current_index(self.cards.count() - 1)

    def _append_card(self) -> None:
        """新增一张带连续编号的示例卡片。"""
        self._card_number += 1
        card = self._make_card(f"自定义卡片 {self._card_number}", "这张卡片是在运行过程中加入的。")
        self.cards.add_slide(card)

    def _show_wheel(self) -> None:
        """补充到至少十八张卡片，从中段展示两侧渐隐。"""
        for _ in range(self.cards.count(), 18):
            self._append_card()
        if self.card_controls_position.selected_key() == "vertical_center":
            self.card_controls_position.set_selected_key("horizontal_center")
        self.indicator.set_selected_key("dots")
        self.cards.set_current_index(self.cards.count() // 2)

    def _remove_card(self) -> None:
        """移出并释放当前示例卡片。"""
        card = self.cards.take_slide(self.cards.current_index())
        if card is not None:
            card.deleteLater()
        if not self.cards.count():
            self.card_status.setText("添加卡片后可继续轮播")

    def _sync_remove(self, index: int) -> None:
        """仅在存在当前页面时允许移除。

        Args:
            index: 当前页的索引，无页面时为 −1。
        """
        self.remove_page.set_is_disabled(index < 0)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = CarouselDemo()
    demo.show()
    sys.exit(app.exec())
