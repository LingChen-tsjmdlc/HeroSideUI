"""用项目卡片、筛选标签和图片图库演示 FlowLayout。"""

import sys
from functools import partial

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QApplication, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from hero_side_ui import (
    Body,
    Button,
    Card,
    CardBody,
    Chip,
    FlowLayout,
    HeroSideUIProvider,
    Image,
    ScrollShadow,
    Select,
    SplitView,
    Switch,
    Tabs,
    Text,
    ThemeProvider,
    ThemeSwitcher,
    Title,
    Window,
)
from hero_side_ui._shared.windows import QWIDGETSIZE_MAX

_DEFAULT_GALLERY_MODE = "uniform"
_PROJECTS = (
    ("设计系统", "整理组件状态、主题令牌和交互规范。", "设计", "secondary", 184),
    ("发布面板", "查看版本记录与构建结果。", "发布", "success", 120),
    ("资源管理", "在项目内查找引用的图片、图标和字体。", "素材", "primary", 152),
    ("使用指南", "从安装到组合复杂界面，包含示例、配置和故障排查。", "文档", "warning", 212),
    ("回归报告", "检查本周的交互和平台回归。", "测试", "danger", 132),
    ("需求看板", "记录待评估的新功能与使用反馈。", "规划", "secondary", 160),
    ("工作区设置", "管理布局偏好和编辑快捷键。", "设置", "primary", 116),
)
_RANDOM_IMAGE = "https://uapis.cn/api/v1/random/image"
_BING_DAILY = "https://uapis.cn/api/v1/image/bing-daily"
_IMAGE_SIZES = (
    (180, 120),
    (150, 210),
    (195, 195),
    (155, 120),
    (170, 210),
    (185, 105),
    (150, 195),
    (190, 135),
    (160, 160),
    (180, 140),
)
_IMAGE_SOURCES = (_RANDOM_IMAGE,) * (len(_IMAGE_SIZES) - 1) + (_BING_DAILY,)
_RANDOM_RETRIES = 2
_IMAGE_FITS = (
    ("contain", "完整显示"),
    ("cover", "裁剪铺满"),
    ("fill", "拉伸铺满"),
    ("scale-down", "仅缩小"),
    ("none", "原始尺寸"),
)


class _PreviewImage(Image):
    """将原图比例和远程加载接入图库预览。"""

    def __init__(self, src: str | QImage, width: int, height: int, seen: set[bytes]) -> None:
        """创建图库图片，并允许布局在建议尺寸之外调整两边。

        Args:
            src: Image 支持的图片来源。
            width: 自然换行模式使用的建议宽度。
            height: 与建议宽度配套的比例高度。
            seen: 当前图库已经接受的远程图片内容。
        """
        self._preview_size = QSize(width, height)
        self._source_ratio: float | None = None
        self._preserve_ratio = False
        self._remote_source = (
            src if isinstance(src, str) and src in (_RANDOM_IMAGE, _BING_DAILY) else None
        )
        self._waiting = self._remote_source is not None
        self._retries = _RANDOM_RETRIES if self._remote_source == _RANDOM_IMAGE else 0
        self._seen = seen
        super().__init__(
            src=None if self._waiting else src,
            width=width,
            height=height,
            radius="md",
            object_fit="contain",
            is_loading=self._waiting,
        )
        # 显式提供两边尺寸，确保异步加载完成后仍由布局决定实际尺寸。
        self.setMinimumSize(0, 0)
        self.setMaximumSize(QWIDGETSIZE_MAX, QWIDGETSIZE_MAX)
        policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def sizeHint(self) -> QSize:
        """返回未受列宽限制时的图片尺寸。"""
        return QSize(self._preview_size)

    def heightForWidth(self, width: int) -> int:
        """按当前模式的比例计算给定列宽所需的高度。

        Args:
            width: 布局分配给图片的宽度。
        """
        ratio = self._source_ratio if self._preserve_ratio else None
        if ratio is None:
            ratio = self._preview_size.height() / self._preview_size.width()
        return max(1, round(width * ratio))

    def set_preview_mode(self, preserve_ratio: bool, fit: str) -> None:
        """同步当前排布模式与图片适配选项。

        Args:
            preserve_ratio: 是否按原图比例确定高度并完整显示。
            fit: 其他排布模式下使用的 Image 适配方式。
        """
        self._preserve_ratio = preserve_ratio
        self.set_object_fit("contain" if preserve_ratio else fit)
        self.updateGeometry()

    def start_loading(self) -> None:
        """首次打开图库时将远程图片交给 Image 的节流队列。"""
        if self._waiting:
            self._waiting = False
            self.set_src(self._remote_source)
            self.set_is_loading(False)

    def _apply_natural_size_from(self, pixmap: QPixmap) -> None:
        """记录原图比例并通知布局重新测量，实际尺寸由布局分配。

        Args:
            pixmap: Image 已经解码的图片。
        """
        size = pixmap.deviceIndependentSize()
        if not size.isEmpty():
            self._source_ratio = size.height() / size.width()
            self.updateGeometry()

    def _on_loaded(self, pixmap: QPixmap) -> None:
        """在显示前跳过图库里已经存在的远程图片。

        Args:
            pixmap: Image 下载并解码的图片。
        """
        if self._remote_source is not None:
            sample = pixmap.toImage().scaled(
                32,
                32,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            sample = sample.convertToFormat(QImage.Format.Format_ARGB32)
            signature = sample.constBits().tobytes()
            if signature in self._seen:
                self._on_failed()
                return
            self._seen.add(signature)
        super()._on_loaded(pixmap)

    def _on_failed(self) -> None:
        """重新排队加载失败或重复的随机图，重试用尽后显示状态。"""
        if self._retries:
            self._retries -= 1
            # 等当前网络回调释放旧请求，再将重试交回 Image 的节流队列。
            QTimer.singleShot(0, self, self._retry)
            return
        super()._on_failed()
        message = Text("图片暂未加载", size="sm", transparency=0.7, selectable=False)
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        overlay = QVBoxLayout(self)
        overlay.setContentsMargins(0, 0, 0, 0)
        overlay.addWidget(message)

    def _retry(self) -> None:
        """将随机图请求重新加入公共节流队列。"""
        self.set_src(self._remote_source)


class FlowLayoutDemo(Window):
    """用同一组控件比较四种排法，并提供常用的运行时配置。"""

    def __init__(self, *, image_sources: tuple[str | QImage, ...] = _IMAGE_SOURCES) -> None:
        """创建可调宽度的卡片、标签和图片预览。

        Args:
            image_sources: 图库素材，默认沿用 Image demo 的图源。
        """
        super().__init__(width=1050, height=740, min_width=620, min_height=430)
        self.setWindowTitle("FlowLayout 流式布局")

        tag_host = QWidget()
        self.tags = FlowLayout(tag_host, h_spacing=10, v_spacing=10)
        for name in ("全部项目", "本周更新", "需要评审", "已收藏"):
            self.tags.addWidget(Chip(name, variant="flat", color="primary", is_closable=True))
        self._tag_number = 0

        gallery_host = QWidget()
        image_host = QWidget()
        options = dict(
            h_spacing=10,
            v_spacing=10,
            mode=_DEFAULT_GALLERY_MODE,
            align_items="top",
            min_item_width=160,
        )
        self.gallery = FlowLayout(gallery_host, **options)
        self.image_gallery = FlowLayout(image_host, **options)
        self._gallery_layouts = (self.gallery, self.image_gallery)
        self.cards = []
        for title, description, category, color, height in _PROJECTS:
            body = CardBody()
            body.layout().addWidget(Text(title, weight="bold", selectable=False))
            body.layout().addWidget(Body(description, selectable=False))
            body.layout().addStretch(1)
            body.layout().addWidget(
                Chip(category, size="sm", color=color, variant="flat"),
                alignment=Qt.AlignmentFlag.AlignLeft,
            )
            card = Card(shadow="none")
            card.setMinimumHeight(height)
            card.add_body(body)
            self.gallery.addWidget(card)
            self.cards.append(card)
        self._allow_card_growth()
        ThemeProvider.instance().theme_changed.connect(self._allow_card_growth)

        seen: set[bytes] = set()
        self.images = [
            _PreviewImage(src, width, height, seen)
            for src, (width, height) in zip(image_sources, _IMAGE_SIZES, strict=True)
        ]
        for image in self.images:
            self.image_gallery.addWidget(image)

        self.preview = ScrollShadow()
        self.image_preview = ScrollShadow()
        for scroll in (self.preview, self.image_preview):
            scroll.layout().setContentsMargins(10, 8, 6, 0)
            scroll.layout().setSpacing(8)
        self.preview.add_widget(Text("筛选标签", weight="bold", selectable=False))
        self.preview.add_widget(tag_host)
        self.preview.add_widget(gallery_host)
        self.image_preview.add_widget(image_host)
        # 用末尾伸缩项保持顶对齐，让图库按实际宽度取得完整的内容高度。
        self.preview.add_stretch()
        self.image_preview.add_stretch()
        self.previews = Tabs(variant="underlined", color="primary", size="sm", full_width=True)
        self.previews.add_tab("卡片与标签", self.preview, key="cards")
        self.previews.add_tab("图片图库", self.image_preview, key="images")

        self.controls = ScrollShadow(is_enabled=False)
        self.controls.setMinimumWidth(220)
        self.controls.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        self.controls.layout().setContentsMargins(0, 0, 10, 0)
        self.controls.layout().setSpacing(8)
        self.mode = self._choice(
            "排布模式",
            (
                ("flow", "自然换行"),
                ("adaptive", "等宽网格"),
                ("waterfall", "瀑布流"),
                ("uniform", "等高网格"),
            ),
            _DEFAULT_GALLERY_MODE,
            self._set_gallery_mode,
        )
        self.image_fit = self._choice("图片适配", _IMAGE_FITS, "contain", self._set_image_fit)
        self.image_fit_hint = Text("瀑布流按原图比例完整显示", size="sm", selectable=False)
        self.controls.add_widget(self.image_fit_hint)
        self.previews.selection_changed.connect(self._sync_image_controls)
        self._sync_image_controls()
        self.justify = self._choice(
            "水平对齐",
            (
                ("start", "起始侧"),
                ("center", "居中"),
                ("end", "结束侧"),
                ("space-between", "两端对齐"),
            ),
            "start",
            self._set_justify,
        )
        self._choice(
            "同行垂直对齐",
            (("top", "顶部"), ("center", "居中"), ("bottom", "底部")),
            "top",
            self._set_align_items,
        )
        spacing_choices = (("0", "0 px"), ("10", "10 px"), ("20", "20 px"))
        self._choice("水平间距", spacing_choices, "10", partial(self._set_spacing, "h"))
        self._choice("垂直间距", spacing_choices, "10", partial(self._set_spacing, "v"))
        self.minimum = self._choice(
            "最小列宽",
            (("130", "130 px"), ("160", "160 px"), ("200", "200 px")),
            "160",
            self._set_item_widths,
        )
        self.maximum = self._choice(
            "最大列宽",
            (("0", "无上限"), ("220", "220 px"), ("280", "280 px")),
            "0",
            self._set_item_widths,
        )
        self.rtl = Switch("从右到左", size="sm")
        self.rtl.selected_changed.connect(self._set_layout_direction)
        self.controls.add_widget(self.rtl)

        self.add_tag = Button("插入标签", variant="flat", size="sm")
        self.add_tag.clicked.connect(self._insert_tag)
        self.remove_tag = Button("移除末项", variant="flat", size="sm")
        self.remove_tag.clicked.connect(self._remove_tag)
        self.restore_tags = Button("恢复隐藏标签", variant="flat", size="sm")
        self.restore_tags.clicked.connect(self._restore_tags)
        for button in (self.add_tag, self.remove_tag, self.restore_tags):
            self.controls.add_widget(button)

        self.workspace = SplitView([self.controls, self.previews], initial_sizes=(220, 790))
        header = QHBoxLayout()
        header.addWidget(Title("流式布局", level=2, selectable=False), 1)
        header.addWidget(ThemeSwitcher(size="sm"))
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(20, 16, 20, 16)
        column.addLayout(header)
        column.addWidget(
            Body("拖动分隔线改变宽度，比较不同模式下的卡片和图片排布。", selectable=False)
        )
        column.addWidget(self.workspace, 1)
        self.set_content(page)

    def _choice(self, label, options, selected, setter) -> Select:
        """在配置面板添加一个单选控件。

        Args:
            label: 控件标题。
            options: 键与显示文字组成的选项。
            selected: 默认选项的键。
            setter: 响应选项变化的回调。

        Returns:
            已加入配置面板的选择控件。
        """
        choice = Select(
            items=[{"key": key, "label": text} for key, text in options],
            label=label,
            default_selected_keys=[selected],
            disallow_empty_selection=True,
            size="sm",
        )
        choice.selection_changed.connect(lambda key: setter(key) if key is not None else None)
        self.controls.add_widget(choice)
        return choice

    def _set_gallery_mode(self, mode: str) -> None:
        """切换卡片和图片的排布模式。"""
        for layout in self._gallery_layouts:
            layout.set_mode(mode)
        self._set_image_fit(self.image_fit.selected_key() or "contain")
        self._sync_image_controls()

    def _set_image_fit(self, fit: str) -> None:
        """应用图片适配设置，瀑布流始终采用原图比例。"""
        preserve_ratio = self.mode.selected_key() == "waterfall"
        for image in self.images:
            image.set_preview_mode(preserve_ratio, fit)

    def _sync_image_controls(self) -> None:
        """只在图库显示适配设置，并在首次查看时加载远程图。"""
        show = self.previews.current_key() == "images"
        waterfall = self.mode.selected_key() == "waterfall"
        self.image_fit.setVisible(show and not waterfall)
        self.image_fit_hint.setVisible(show and waterfall)
        if show:
            for image in self.images:
                image.start_loading()

    def _allow_card_growth(self) -> None:
        """允许卡片随等高网格拉伸，主题更新后恢复这项设置。"""
        for card in self.cards:
            card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

    def _set_align_items(self, value: str) -> None:
        """同时调整卡片和图片的垂直对齐。"""
        for layout in self._gallery_layouts:
            layout.set_align_items(value)

    def _set_justify(self, value: str) -> None:
        """同时更新标签、卡片和图片的水平对齐。"""
        for layout in (self.tags, *self._gallery_layouts):
            layout.set_justify(value)

    def _set_spacing(self, axis: str, value: str) -> None:
        """更新各预览区的指定轴间距。"""
        for layout in (self.tags, *self._gallery_layouts):
            setter = layout.set_h_spacing if axis == "h" else layout.set_v_spacing
            setter(int(value))

    def _set_item_widths(self, _value: str) -> None:
        """使用两个宽度选项更新卡片和图片的列宽约束。"""
        minimum = int(self.minimum.selected_key())
        maximum = int(self.maximum.selected_key())
        for layout in self._gallery_layouts:
            layout.set_item_widths(minimum, maximum or None)

    def _set_layout_direction(self, rtl: bool) -> None:
        """镜像各预览区的子项位置。"""
        direction = Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight
        for layout in (self.tags, *self._gallery_layouts):
            layout.parentWidget().setLayoutDirection(direction)

    def _insert_tag(self) -> None:
        """在最前面插入一个新标签。"""
        self._tag_number += 1
        tag = Chip(
            f"自定义 {self._tag_number}", variant="flat", color="secondary", is_closable=True
        )
        self.tags.insertWidget(0, tag)

    def _remove_tag(self) -> None:
        """移除并销毁最后一个标签。"""
        item = self.tags.takeAt(self.tags.count() - 1)
        if item is not None:
            widget = item.widget()
            widget.hide()
            widget.deleteLater()

    def _restore_tags(self) -> None:
        """恢复通过关闭按钮隐藏的标签。"""
        for index in range(self.tags.count()):
            self.tags.itemAt(index).widget().show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = FlowLayoutDemo()
    demo.show()
    sys.exit(app.exec())
