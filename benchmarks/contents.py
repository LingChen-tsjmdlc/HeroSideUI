"""性能基准使用的真实内容池。

素材名、副标题和快捷键按美术资产命名的实际习惯编写，覆盖短名、长中文、
中英混排、全角标点与被截断的情况。所有选项的 key 固定为 ``"0"`` 到
``"11"``，与旧的选中项断言保持一致。
"""

from __future__ import annotations

# 12 条素材名，最长一条 26 个字符，用于触发列表项的省略号截断
ASSET_LABELS = (
    "角色_林蹊_默认套装",
    "环境_废弃信号塔_夜间_雨水积水面反光_最终交付版",
    "道具_工具箱_打开状态",
    "特效_传送门_紫色_循环播放",
    "角色_学徒_训练装（待返修）",
    "地形_山谷_远景_LOD1",
    "界面_主菜单_底板_九宫格",
    "动画_待机_呼吸_循环",
    "角色_守门人_披风_布料模拟结果_第二版",
    "载具_小型飞行器_受损状态",
    "材质_金属_生锈_粗糙度变体",
    "场景_集市_摊主_三号摊",
)

ASSET_DESCRIPTIONS = (
    "PBR · 4K 贴图 · 12 万面",
    "PBR · 8K 贴图 · 场景合并导出",
    "",
    "粒子 · 24 帧循环",
    "待返修 · 缺少碰撞体",
    "LOD1 · 远景专用",
    "",
    "骨骼动画 · 120 帧",
    "布料模拟 · 缓存 2.3 GB",
    "受损 · 三个材质槽待重做",
    "粗糙度变体 · 4 档",
    "",
)

ASSET_SHORTCUTS = ("", "Ctrl+1", "", "Ctrl+2", "", "", "Ctrl+3", "", "", "Ctrl+4", "", "")

# 第 4、9 项同时禁用并换成隐藏图标，保持「不可选的就是已隐藏素材」这一语义
ASSET_ICONS = (
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-slash-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
    "heroicons--eye-slash-solid",
    "heroicons--eye-solid",
    "heroicons--eye-solid",
)

DISABLED_INDEXES = frozenset({4, 9})

# 分隔线画在分组切换处，第 5 项之后切到地形与界面
DIVIDER_INDEXES = frozenset({5, 9})

# 超长中文单行，专门压文本度量与截断
LONG_LABELS = (
    "环境_废弃信号塔_夜间_雨水积水面反光_最终交付版_含远景雾效与体积光_版本三",
    "角色_守门人_披风_布料模拟结果_第二版_含风力扰动与雨水浸润形变",
    "场景_集市_摊主_三号摊_包含货架与遮阳棚_导出版已合并静态网格",
)

# 分组标题，配 Listbox 的分组装配
SECTION_TITLES = ("角色", "环境与地形", "其他资源")


def asset_options() -> list[dict]:
    """构造带真实文案、副标题、快捷键、图标、禁用与分隔线的选项。

    Returns:
        12 条可直接传给 Select ／ Autocomplete ／ Dropdown 的字典选项。
    """
    return [
        {
            "key": str(i),
            "label": ASSET_LABELS[i],
            "description": ASSET_DESCRIPTIONS[i],
            "shortcut": ASSET_SHORTCUTS[i],
            "start_content": ASSET_ICONS[i],
            "is_disabled": i in DISABLED_INDEXES,
            "show_divider": i in DIVIDER_INDEXES,
        }
        for i in range(len(ASSET_LABELS))
    ]


def plain_options() -> list[dict]:
    """构造只有键和文案的最简选项，对应最常见的数据入口。

    Returns:
        12 条仅含 ``key`` 与 ``label`` 的字典选项。
    """
    return [{"key": str(i), "label": ASSET_LABELS[i]} for i in range(len(ASSET_LABELS))]


def long_options() -> list[dict]:
    """构造全部为超长中文的选项，用于文本度量与截断路径。

    Returns:
        3 条超长文案选项。
    """
    return [{"key": str(i), "label": text} for i, text in enumerate(LONG_LABELS)]


def menu_options() -> list[dict]:
    """构造右键菜单与菜单栏使用的选项。

    ContextMenu 与 MenuBar 会严格校验字典字段名，超出允许集合直接抛
    ``TypeError``；图标走 ``icon``、主文案走 ``content``，与 Select 使用的
    ``start_content`` / ``label`` 不通用。

    Returns:
        12 条菜单项字典。
    """
    return [
        {
            "key": str(i),
            "content": ASSET_LABELS[i],
            "description": ASSET_DESCRIPTIONS[i],
            "shortcut": ASSET_SHORTCUTS[i],
            "icon": ASSET_ICONS[i],
            "is_disabled": i in DISABLED_INDEXES,
            "show_divider": i in DIVIDER_INDEXES,
        }
        for i in range(len(ASSET_LABELS))
    ]
