import os

import nonebot
import nonebot.plugin
from nonebot.adapters.onebot.v11 import Adapter as OneBotV11Adapter

from qqbot.core.logging import logger
from qqbot.core.settings import get_runtime_environment

PLUGIN_MODULES = [
    "qqbot.plugins.startup",
    "qqbot.plugins.v2_main",
]


def _should_enable_test_events() -> bool:
    raw_value = os.getenv("QQBOT_ENABLE_TEST_EVENTS", "")
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def main() -> None:
    logger.info("🚀 Starting QQ Bot with loguru logging...")

    nonebot.init()
    nonebot.get_driver().register_adapter(OneBotV11Adapter)

    for plugin_module in PLUGIN_MODULES:
        nonebot.load_plugin(plugin_module)

    if _should_enable_test_events():
        nonebot.load_plugin("qqbot.plugins.test_events")
        logger.info(
            "[startup] Debug test_events plugin enabled",
            extra={"environment": get_runtime_environment()},
        )

    logger.info(
        "[startup] Loaded plugins: {}",
        nonebot.plugin.get_loaded_plugins(),
    )
    nonebot.run()


if __name__ == "__main__":
    main()
