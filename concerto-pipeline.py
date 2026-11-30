import sys
import time

from concerto_ci import Context, Manual, Pipeline, Push, Target

# test_asyncio.py connects to 127.0.0.1:6379, so the Redis server is published on that port.
REDIS_CONTAINER = "concerto-redis-asyncio-tests"
REDIS_IMAGE = "redis:7"


class UnitTests(Target):
    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"]),
        Manual(),
    ]
    runner_tags = ["docker"]
    environment = {"CONFIGURATION": "Debug"}

    def setup(self, ctx: Context) -> None:
        # A container left behind by a build that was killed would hold the port.
        ctx.run(["docker", "rm", "-f", REDIS_CONTAINER], check=False)
        ctx.run(["docker", "run", "-d", "--rm", "--name", REDIS_CONTAINER, "-p", "127.0.0.1:6379:6379", REDIS_IMAGE])
        for _ in range(30):
            if ctx.run(["docker", "exec", REDIS_CONTAINER, "redis-cli", "ping"], check=False) == 0:
                return
            time.sleep(1)
        raise RuntimeError("Redis didn't answer within 30 seconds.")

    def execute(self, ctx: Context) -> None:
        # The virtual environment's Python, which has redis and pytest from requirements.txt.
        ctx.run([sys.executable, "-m", "pytest", "-v", "-s", "-p", "no:cacheprovider", "test_asyncio.py"])

    def teardown(self, ctx: Context) -> None:
        ctx.run(["docker", "rm", "-f", REDIS_CONTAINER], check=False)


class MyPipeline(Pipeline):
    requirements_file = "requirements.txt"
    targets = [UnitTests]
