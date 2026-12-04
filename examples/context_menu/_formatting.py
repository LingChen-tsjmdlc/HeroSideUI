"""展示纯图标富文本工具条与横排五区域对照。"""

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QTextBlockFormat,
    QTextCharFormat,
    QTextListFormat,
)

from hero_side_ui import Button, Switch, Text, Textarea

_INLINE_ACTIONS = (
    ("bold", "加粗", "lucide:bold"),
    ("italic", "斜体", "lucide:italic"),
    ("underline", "下划线", "lucide:underline"),
    ("strike", "删除线", "lucide:strikethrough"),
    ("inline-code", "行内代码", "lucide:code"),
)
_ACTIVE_FORMATS = {
    "bold": lambda fmt: fmt.fontWeight() >= QFont.Weight.Bold,
    "italic": QTextCharFormat.fontItalic,
    "underline": QTextCharFormat.fontUnderline,
    "strike": QTextCharFormat.fontStrikeOut,
    "inline-code": QTextCharFormat.fontFixedPitch,
}
_COLORS = {
    "color-red": "#E54865",
    "color-green": "#20976B",
    "color-sky": "#2487CC",
    "color-indigo": "#756CEF",
    "color-navy": "#395B9A",
}
_LIST_STYLES = {
    "list-bullets": QTextListFormat.Style.ListDisc,
    "list-numbers": QTextListFormat.Style.ListDecimal,
}
_ALIGNMENTS = {
    "align-left": Qt.AlignmentFlag.AlignLeft,
    "align-center": Qt.AlignmentFlag.AlignHCenter,
    "align-right": Qt.AlignmentFlag.AlignRight,
}
_INDENTS = {"indent-none": 0, "indent-one": 1, "indent-two": 2}


def _icon_item(key, label, icon, **options):
    """构造带提示的纯图标工具条入口。

    Args:
        key: 菜单项键。
        label: 悬停提示和无障碍名称。
        icon: Iconify 图标名称。
        **options: 额外的菜单项配置。

    Returns:
        可直接传给 ContextMenu 的菜单项配置。
    """
    return dict(key=key, content=label, icon=icon, icon_only=True, **options)


def _toolbar_items():
    """按段落、行内格式、布局和编辑操作组织图标。

    Returns:
        带分隔线和颜色子菜单的横排节点。
    """
    return [
        _icon_item(
            "list-style",
            "列表",
            "lucide:list",
            show_divider=True,
            children=[
                ("list-none", "普通段落"),
                ("list-bullets", "项目符号"),
                ("list-numbers", "编号列表"),
            ],
        ),
        *(_icon_item(key, label, icon) for key, label, icon in _INLINE_ACTIONS),
        _icon_item(
            "text-color",
            "文字颜色",
            "lucide:baseline",
            show_divider=True,
            children=[
                ("color-default", "恢复主题文字色"),
                ("color-red", "玫红"),
                ("color-green", "绿色"),
                dict(
                    key="color-families",
                    content="按色系",
                    children=[
                        dict(
                            key="color-blue",
                            content="蓝色",
                            children=[
                                ("color-sky", "天蓝"),
                                dict(
                                    key="color-blue-dark",
                                    content="深色",
                                    children=[
                                        ("color-indigo", "靛蓝"),
                                        ("color-navy", "海军蓝"),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
        _icon_item(
            "alignment",
            "段落对齐",
            "lucide:align-left",
            children=[
                ("align-left", "左对齐"),
                ("align-center", "居中"),
                ("align-right", "右对齐"),
            ],
        ),
        _icon_item(
            "indentation",
            "段落缩进",
            "lucide:list-indent-increase",
            show_divider=True,
            children=[
                ("indent-none", "无缩进"),
                ("indent-one", "一级缩进"),
                ("indent-two", "二级缩进"),
            ],
        ),
        _icon_item("clear-characters", "清除字符格式", "lucide:eraser"),
        _icon_item("copy-selection", "复制选区", "lucide--copy"),
    ]


def _selected_blocks(cursor):
    """枚举选区跨过的段落。

    Args:
        cursor: 持有当前选区的编辑器光标。

    Yields:
        与选区相交的文本块。
    """
    block = cursor.document().findBlock(cursor.selectionStart())
    while block.isValid() and block.position() < cursor.selectionEnd():
        yield block
        block = block.next()


def _selected_formats(cursor):
    """读取与当前选区相交的文本格式。

    Args:
        cursor: 持有当前选区的编辑器光标。

    Yields:
        与选区相交的每段字符格式。
    """
    start, end = cursor.selectionStart(), cursor.selectionEnd()
    for block in _selected_blocks(cursor):
        for entry in block:
            fragment = entry.fragment()
            position = fragment.position()
            if position < end and position + fragment.length() > start:
                yield fragment.charFormat()


def _apply_paragraph_format(cursor, key):
    """对选区覆盖的段落应用列表、对齐或缩进。

    Args:
        cursor: 持有当前选区的编辑器光标。
        key: 选中的段落操作键。
    """
    if key == "list-none":
        cursor.beginEditBlock()
        for block in tuple(_selected_blocks(cursor)):
            if text_list := block.textList():
                text_list.remove(block)
        cursor.endEditBlock()
    elif key in _LIST_STYLES:
        cursor.createList(_LIST_STYLES[key])
    else:
        style = QTextBlockFormat()
        if key in _ALIGNMENTS:
            style.setAlignment(_ALIGNMENTS[key])
        else:
            style.setIndent(_INDENTS[key])
        cursor.mergeBlockFormat(style)


def add_formatting_example(demo, layout):
    """添加可连续切换格式的纯图标选区工具条。

    Args:
        demo: 提供菜单绑定和章节布局的示例窗口。
        layout: 示例页面的纵向布局。
    """
    editor = Textarea(
        label="选中文字后使用工具条",
        value="这段文字可以改变格式。试试加粗、斜体和下划线。\n也可以跨行选取，切换列表、文字颜色或段落排版。",
    )
    editor.setObjectName("富文本格式工具条")
    edit = editor.text_edit
    edit.setAcceptRichText(True)
    menu = demo.bind_menu(
        editor,
        orientation="horizontal",
        trigger_on_selection=True,
        trigger_on_context_menu=False,
        close_on_select=False,
        selection_mode="multiple",
        selected_keys=(),
        hide_selected_icon=True,
        items=_toolbar_items(),
    )

    def sync_formatting():
        """仅在整段选区已使用某个格式时点亮对应图标。"""
        cursor = edit.textCursor()
        if not cursor.hasSelection():
            return
        formats = tuple(_selected_formats(cursor))
        active = {
            key
            for key, matches in _ACTIVE_FORMATS.items()
            if formats and all(map(matches, formats))
        }
        if active != menu.selected_keys():
            menu.set_selected_keys(active)

    def apply_format(key):
        """将一种格式合入当前选区，保留其他格式与选区范围。

        Args:
            key: 触发的格式键。
        """
        cursor = edit.textCursor()
        if not cursor.hasSelection():
            return
        if key == "copy-selection":
            edit.copy()
            return
        if key == "clear-characters":
            cursor.setCharFormat(QTextCharFormat())
            return
        if key not in _ACTIVE_FORMATS and not key.startswith("color-"):
            _apply_paragraph_format(cursor, key)
            return
        enabled = key not in menu.selected_keys()
        style = QTextCharFormat()
        if key == "bold":
            style.setFontWeight(QFont.Weight.Bold if enabled else QFont.Weight.Normal)
        elif key == "italic":
            style.setFontItalic(enabled)
        elif key == "underline":
            style.setFontUnderline(enabled)
        elif key == "strike":
            style.setFontStrikeOut(enabled)
        elif key == "inline-code":
            fixed_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
            style.setFontFamilies((fixed_font if enabled else edit.font()).families())
            style.setFontFixedPitch(enabled)
        else:
            # 空前景画刷会恢复编辑器的主题文字色。
            color = _COLORS.get(key)
            style.setForeground(QBrush(QColor(color)) if color else QBrush())
        cursor.mergeCharFormat(style)
        sync_formatting()

    menu.about_to_show.connect(sync_formatting)
    menu.action.connect(apply_format)
    edit.selectionChanged.connect(sync_formatting)
    edit.textChanged.connect(sync_formatting)
    compact = Switch("限制宽度，滚轮横向滚动", size="sm")
    compact.setObjectName("限制格式工具条宽度")
    compact.selected_changed.connect(lambda checked: menu.set_max_width(280 if checked else None))
    demo.add_section(layout, "纯图标格式工具条", [compact])
    layout.addWidget(editor)


def add_region_comparison(demo, layout):
    """在同一个横排菜单中对照纯图标项和完整的五区域项。

    Args:
        demo: 提供菜单绑定和章节布局的示例窗口。
        layout: 示例页面的纵向布局。
    """
    trigger = Button("对照纯图标与五区域", variant="bordered")
    menu = demo.bind_menu(
        trigger,
        orientation="horizontal",
        items=[
            dict(
                key="compact",
                content="复制",
                icon="lucide--copy",
                icon_only=True,
                show_divider=True,
            ),
            dict(
                key="all-regions",
                icon="lucide--copy",
                start_widget=Text("选区", size="sm"),
                content="复制所选文字",
                end_widget=Text("纯文本", size="sm"),
                shortcut="Ctrl+C",
            ),
        ],
    )
    trigger.clicked.connect(
        lambda: menu.popup_near(
            QRect(trigger.mapToGlobal(QPoint()), trigger.size()), source=trigger, placement="bottom"
        )
    )
    demo.add_section(layout, "横排菜单项密度对照", [trigger])
