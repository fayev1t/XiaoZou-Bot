from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EnvCentralizationContractTests(unittest.TestCase):
    def read_text(self, relative_path: str) -> str:
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_service_compose_layout_is_repo_baseline(self) -> None:
        for relative_path in (
            "docker/postgres/compose.yml",
            "docker/napcat/compose.yml",
        ):
            with self.subTest(path=relative_path):
                self.assertTrue((ROOT / relative_path).exists())

        self.assertFalse((ROOT / "docker" / "docker-compose.yml").exists())
        self.assertFalse((ROOT / "docker" / "Dockerfile").exists())
        # searxng / crawl4ai 已随 websearch 工具 Tavily/Exa 化下线
        # （2026-07-18 下线容器，2026-07-24 删除 compose 目录）——防回潮。
        self.assertFalse((ROOT / "docker" / "searxng").exists())
        self.assertFalse((ROOT / "docker" / "crawl4ai").exists())

    def test_pyproject_no_longer_depends_on_crawl4ai(self) -> None:
        pyproject_text = self.read_text("pyproject.toml")

        self.assertNotIn('"crawl4ai', pyproject_text)

    def test_env_example_defaults_to_postgres_and_documents_docker_settings(
        self,
    ) -> None:
        env_example = self.read_text(".env.example")

        self.assertIn(
            "DATABASE_URL=postgresql+asyncpg://admin:your_postgres_password@your_docker_service_host:7504/mydb",
            env_example,
        )
        self.assertIn("PORT=7500", env_example)
        self.assertNotIn("sqlite+aiosqlite", env_example)
        self.assertNotIn("sqlite", env_example.lower())

        for key in (
            "NAPCAT_WEBUI_HOST_PORT=7501",
            "NAPCAT_HTTP_HOST_PORT=7502",
            "NAPCAT_WS_HOST_PORT=7503",
            "POSTGRES_USER=admin",
            "POSTGRES_PASSWORD=your_postgres_password",
            "POSTGRES_DB=mydb",
            "POSTGRES_HOST_PORT=7504",
            "WEBSEARCH_PROVIDER=exa",
            "TAVILY_API_KEY=",
            # Prompt 快照（待办 #11）：模板默认开启采集（代码默认关闭，
            # 由部署侧显式决定）
            "PROMPT_SNAPSHOT_ENABLED=true",
            "PROMPT_SNAPSHOT_DIR=./runtime_data/prompt_snapshots",
            "PROMPT_SNAPSHOT_KEEP=200",
            "PROMPT_SNAPSHOT_SCOPES=group,system",
            # 滚动记忆压缩（开发文档/v2.0/03-上下文投影与记忆.md）：模板默认关闭，
            # 单群灰度后开
            "MEMORY_COMPACTION_ENABLED=false",
            "MEMORY_COMPACTION_SCOPES=",
            "MEMORY_SUMMARY_MAX_CHARS=1200",
            "MEMORY_COMPACTION_TRIGGER_EVENTS=250",
            "MEMORY_COMPACTION_KEEP_EVENTS=150",
            # 静默叫醒（2026-08-03）：模板给出代码默认值 600 秒；0/负数关闭
            "SILENCE_REFLECTION_SECONDS=600",
            # LLM 路由：注册表在 config/model_providers.json（2026-07-28 起是
            # **唯一**来源，无扁平 env 回落），模板只保留路径覆写键的注释示例
            "# MODEL_PROVIDERS_PATH=",
        ):
            with self.subTest(key=key):
                self.assertIn(key, env_example)

        # 扁平 LLM 服务商配置已于 2026-07-28 删除：两个真相源会让"改了 .env
        # 不生效"要靠记优先级才能解释，且那条路径把唯一端点硬标成 vision，
        # 与 planner/replyer 改用纯文本模型直接冲突。2026-07-29 全局采样缺省
        # （LLM_TEMPERATURE / LLM_MAX_TOKENS）也收进 model_providers.json 的
        # settings 段——.env 里不再有任何 LLM 键。防回潮。
        for retired in (
            "LLM_PROVIDER=",
            "LLM_API_KEY=",
            "LLM_MODEL=",
            "LLM_BASE_URL=",
            "LLM_TEMPERATURE=",
            "LLM_MAX_TOKENS=",
        ):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, env_example)

        # websearch 的 SearXNG + Crawl4AI 容器方案已下线（2026-07-18 Tavily
        # 化），env 模板不应再出现两者的配置（防回潮，同 sqlite 断言风格）。
        self.assertNotIn("SEARXNG", env_example)
        self.assertNotIn("CRAWL4AI", env_example)
        # 记忆只由实时触顶驱动且一次触顶只做一次 merge：不再保留会引入
        # 时间门槛或输入分块的旧配置。
        self.assertNotIn("MEMORY_COMPACTION_MIN_INTERVAL_SECONDS", env_example)
        self.assertNotIn("MEMORY_COMPACTION_MAX_INPUT_CHARS", env_example)

    def test_model_providers_template_exists_and_real_file_gitignored(self) -> None:
        """多服务商 LLM 注册表走 config/model_providers.json：模板必须存在且是合法
        JSON（providers/roles/settings 三段），真实文件含 api_key 必须被
        .gitignore 排除。"""
        template = ROOT / "config" / "model_providers.example.json"
        self.assertTrue(template.exists())
        data = json.loads(template.read_text(encoding="utf-8"))
        for section in ("providers", "roles", "settings"):
            with self.subTest(section=section):
                self.assertIn(section, data)
        # groups 可选但模板应示范命名组 + role 引用（2026-08-11）
        self.assertIn("groups", data)
        self.assertIsInstance(data["groups"], dict)
        self.assertTrue(data["groups"])

        self.assertIn("config/model_providers.json", self.read_text(".gitignore"))

    def test_napcat_compose_keeps_current_hardcoded_ports_and_permissions(self) -> None:
        compose_text = self.read_text("docker/napcat/compose.yml")

        self.assertNotIn("env_file:", compose_text)
        self.assertNotIn("version:", compose_text)
        self.assertIn('"7501:6099"', compose_text)
        self.assertIn('"7502:3000"', compose_text)
        self.assertIn('"7503:3001"', compose_text)
        self.assertNotIn("NAPCAT_WEBUI_HOST_PORT", compose_text)
        self.assertNotIn("NAPCAT_HTTP_HOST_PORT", compose_text)
        self.assertNotIn("NAPCAT_WS_HOST_PORT", compose_text)
        # NAPCAT_UID/GID 的 env-var 注入曾经是设想，但当前 compose 不再依赖
        # 宿主机 UID/GID（也不再硬编码 user: "1001:1001"）。这里仅约束这两种
        # 旧形态都不应回潮。
        self.assertNotIn("NAPCAT_UID:", compose_text)
        self.assertNotIn("NAPCAT_GID:", compose_text)
        self.assertNotIn('user: "1001:1001"', compose_text)
        self.assertIn("network_mode: bridge", compose_text)
        self.assertIn('      - "./QQ:/app/.config/QQ"', compose_text)
        self.assertNotIn("\nnetworks:\n", compose_text)
        self.assertNotIn("qqbot-napcat-network", compose_text)

    def test_postgres_compose_keeps_current_hardcoded_contract(self) -> None:
        compose_text = self.read_text("docker/postgres/compose.yml")

        self.assertNotIn("env_file:", compose_text)
        self.assertNotIn("version:", compose_text)
        self.assertIn("image: postgres:18-alpine", compose_text)
        self.assertIn("container_name: postgres18_qqbot", compose_text)
        self.assertIn("POSTGRES_USER: admin", compose_text)
        self.assertIn("POSTGRES_PASSWORD: mypassword", compose_text)
        self.assertIn("POSTGRES_DB: mydb", compose_text)
        self.assertNotIn('    user: "1001:1001"', compose_text)
        self.assertIn('"7504:5432"', compose_text)
        self.assertIn('"./postgres-data:/var/lib/postgresql"', compose_text)
        self.assertIn(
            'test: ["CMD-SHELL", "pg_isready -U admin -d mydb"]',
            compose_text,
        )
        self.assertIn("network_mode: bridge", compose_text)
        self.assertNotIn("\nnetworks:\n", compose_text)
        self.assertNotIn("qqbot-postgres-network", compose_text)


if __name__ == "__main__":
    unittest.main()
