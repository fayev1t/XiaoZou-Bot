"""调试专用插件目录 —— 仅由 ``qqbot.main_test`` 入口显式加载。

故意不放 ``src/qqbot/plugins/``。生产入口按 ``qqbot.__main__`` 的
PLUGIN_MODULES 点名加载，本目录不在其中，生产路径不会带上这里的插件。
"""
