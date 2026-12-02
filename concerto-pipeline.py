import time

from concerto_ci import Context, Manual, Pipeline, Push, Target

# test_asyncio.py connects to 127.0.0.1:6379, so the Redis server is published on that port.
REDIS_CONTAINER = "concerto-redis-asyncio-tests"
REDIS_IMAGE = "redis:7"


class RedisTests(Target):
    """The same tests, in a container instead of directly on the runner.

    No official image has both Python and Redis, so the target runs in the official Python image
    and setup installs redis-server into the container. Redis runs in the container itself, on
    127.0.0.1:6379 where test_asyncio.py looks for it, and goes away with the container.
    """

    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"])
    ]
    runner_tags = ["docker"]
    image = "python:3.13-slim"
    environment = {"CONFIGURATION": "Debug", "DEBIAN_FRONTEND": "noninteractive"}

    def setup(self, ctx: Context) -> None:
        ctx.run(["apt-get", "update", "-qq"])
        ctx.run(["apt-get", "install", "-y", "-qq", "--no-install-recommends", "redis-server"])
        # --save "" keeps Redis from writing a dump.rdb into the checkout.
        ctx.run(["redis-server", "--daemonize", "yes", "--bind", "127.0.0.1", "--port", "6379", "--save", ""])
        for _ in range(30):
            if ctx.run(["redis-cli", "ping"], check=False) == 0:
                return
            time.sleep(1)
        raise RuntimeError("Redis didn't answer within 30 seconds.")

    def execute(self, ctx: Context) -> None:
        # pytest comes from requirements.txt.
        ctx.pytest(["-v", "-s", "-p", "no:cacheprovider"], "test_asyncio.py")

    def teardown(self, ctx: Context) -> None:
        # Removing the container stops Redis too; this only ends it cleanly first.
        ctx.run(["redis-cli", "shutdown", "nosave"], check=False)


class UnitTests(Target):
    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"])
    ]
    runner_tags = ["x86", "local", "dev"]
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
        # pytest comes from requirements.txt.
        ctx.pytest(["-v", "-s", "-p", "no:cacheprovider"], "test_asyncio.py")

    def teardown(self, ctx: Context) -> None:
        ctx.run(["docker", "rm", "-f", REDIS_CONTAINER], check=False)

class LoopDemonstration(Target):
    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"])
    ]
    runner_tags = ["x86", "local", "dev"]
    environment = {"CONFIGURATION": "Debug"}

    def setup(self, ctx: Context) -> None:
        print("Setup done")

    def execute(self, ctx: Context) -> None:
        for i in range(20):
            print(f"Loop iteration {i}")
            time.sleep(1)

    def teardown(self, ctx: Context) -> None:
        print("Teardown done")

class BadMathResult(Target):
    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"])
    ]
    runner_tags = ["x86", "local", "dev"]

    def execute(self, ctx: Context) -> None:
        value = 4 / 1
        print(f"Value is {value}")

class FastAPI(Target):
    triggers = [
        Push(branches=["master", "release/*", "cpj/build/*"])
    ]
    requirements_file = "requirements_web.txt"
    runner_tags = ["x86", "local", "dev"]

    def execute(self, ctx: Context) -> None:
        ctx.pytest(["-v", "-p", "no:cacheprovider", "test_web_app.py"])


class MyPipeline(Pipeline):
    requirements_file = "requirements.txt"
    targets = [RedisTests, UnitTests, LoopDemonstration, BadMathResult, FastAPI]
