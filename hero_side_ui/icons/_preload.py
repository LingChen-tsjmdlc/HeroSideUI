"""远程 Iconify 图标的同步预加载（icons 边界层内唯一触碰网络客户端的模块）。"""

from __future__ import annotations


def preload_remote_icons(names: list[str], *, timeout_ms: int = 3000) -> None:
    """同步等待一批远程 ``prefix:name`` 图标下载完成。

    ``mdi:xxx`` 这类远程名走 iconify 在线 API 异步下载；调用方若在下载
    完成前把图标快照进 pixmap（原生 QMenu → NSMenu 转换等），异步到货
    后快照不会刷新——必须先同步等一轮。已有磁盘缓存的图标立即返回。

    失败（离线、名字不存在、网络错误）一律静默：不阻塞调用方，图标
    保持渲染空白的既有降级行为。

    Args:
        names: 远程图标名列表（``prefix:name`` 格式）。
        timeout_ms: 整批下载的最长等待毫秒数。
    """
    remote = [name for name in dict.fromkeys(names) if ":" in name]
    if not remote:
        return
    try:
        # 边界规则：只允许 import 顶层 pyside_iconify；network 子包经
        # 顶层属性访问（不出现 pyside_iconify.network.client 字面量）。
        import pyside_iconify

        client = pyside_iconify.network.client.default_client()
        if client.is_offline():
            return
        request = client.load(remote)
        request.wait(timeout_ms=timeout_ms)
    except Exception:
        # 网络失败不阻塞调用方：与离线降级一致。
        pass
