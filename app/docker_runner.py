import subprocess
import uuid
import os
import time
from pathlib import Path


class DockerRunner:
    def __init__(self, workspace: str = "/tmp/dockerforge_builds", push_to_hub: bool | None = None):
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)

        # Docker Hub publishing is NOT part of the assignment requirements.
        # Keep it OFF by default.
        if push_to_hub is None:
            env = os.getenv("DOCKERFORGE_PUSH_TO_HUB", "false").strip().lower()
            push_to_hub = env in {"1", "true", "yes", "y", "on"}
        self.push_to_hub = bool(push_to_hub)

    def build(self, dockerfile_content: str, repo_path: str) -> dict:
        """Write files, build the image, optionally push it.

        Returns a dict containing stdout/stderr and a success flag.
        """

        tag_id = uuid.uuid4().hex[:8]
        full_tag = f"dockerforge:{tag_id}"

        # 1. Write the Dockerfile
        df_path = Path(repo_path) / "Dockerfile"
        df_path.write_text(dockerfile_content)

        # 2. Write a default .dockerignore
        ignore_path = Path(repo_path) / ".dockerignore"
        if not ignore_path.exists():
            ignore_path.write_text(
                ".git\nnode_modules\nvenv\n__pycache__\n*.pyc\n.env\n"
            )

        docker_user = os.getenv("DOCKER_HUB_USER")
        docker_token = os.getenv("DOCKER_HUB_TOKEN")

        print(f"[DockerRunner] Building: docker build -t {full_tag} {repo_path}")

        # 4. Build
        build_result = subprocess.run(
            ["docker", "build", "-t", full_tag, repo_path],
            capture_output=True,
            text=True,
            timeout=900,
        )

        stdout_log = build_result.stdout
        stderr_log = build_result.stderr
        success = build_result.returncode == 0

        # 5. Optional push
        if success and self.push_to_hub:
            if docker_user and docker_token:
                print(f"[DockerRunner] Logging into Docker Hub as {docker_user}...")
                subprocess.run(
                    ["docker", "login", "-u", docker_user, "--password-stdin"],
                    input=docker_token,
                    capture_output=True,
                    text=True,
                )
            else:
                raise RuntimeError(
                    "DOCKERFORGE_PUSH_TO_HUB is enabled but DOCKER_HUB_USER/DOCKER_HUB_TOKEN are not set."
                )

            docker_hub_tag = f"{docker_user}/dockerforge:{tag_id}"
            subprocess.run(
                ["docker", "tag", full_tag, docker_hub_tag],
                capture_output=True,
                text=True,
            )

            print(f"[DockerRunner] Build successful. Pushing to Hub: {docker_hub_tag}")
            push_result = subprocess.run(
                ["docker", "push", docker_hub_tag],
                capture_output=True,
                text=True,
                timeout=600,
            )

            stdout_log += f"\n\n--- DOCKER PUSH LOGS ---\n{push_result.stdout}"
            stderr_log += f"\n\n--- DOCKER PUSH ERRORS ---\n{push_result.stderr}"

            if push_result.returncode != 0:
                success = False

        return {
            "tag": full_tag,
            "success": success,
            "stdout": stdout_log,
            "stderr": stderr_log,
            "returncode": build_result.returncode,
        }

    def run(self, tag: str) -> dict:
        """Run the built container and verify it starts.

        Important: `docker run -d` can return success even if the app crashes immediately.
        We check container state (docker inspect) and collect logs on failure.
        """

        safe_name = tag.replace("/", "-").replace(":", "-")
        name = f"df-test-{safe_name}"

        # Clean up any previous container with the same name
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, text=True)

        print(f"[DockerRunner] Starting container: docker run --detach --name {name} {tag}")
        start_result = subprocess.run(
            ["docker", "run", "--rm", "--detach", "--name", name, tag],
            capture_output=True,
            text=True,
            timeout=60,
        )

        if start_result.returncode != 0:
            return {
                "success": False,
                "stdout": start_result.stdout,
                "stderr": start_result.stderr,
            }

        container_id = (start_result.stdout or "").strip() or None

        # Poll: container must reach "running" shortly.
        deadline = time.time() + 20
        last_status = None

        while time.time() < deadline:
            inspect = subprocess.run(
                [
                    "docker",
                    "inspect",
                    "--format",
                    "{{.State.Status}}",
                    name,
                ],
                capture_output=True,
                text=True,
            )

            last_status = (inspect.stdout or "").strip() or None
            if last_status == "running":
                break

            # If it already exited/crashed, stop early
            if last_status in {"exited", "dead"}:
                break

            time.sleep(1)

        if last_status != "running":
            logs = subprocess.run(
                ["docker", "logs", "--tail", "200", name],
                capture_output=True,
                text=True,
            )
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, text=True)
            return {
                "success": False,
                "stdout": start_result.stdout,
                "stderr": (logs.stdout or "") + "\n" + (logs.stderr or ""),
            }

        # Running: tail logs briefly then stop.
        logs = subprocess.run(
            ["docker", "logs", "--tail", "50", name],
            capture_output=True,
            text=True,
        )

        subprocess.run(["docker", "stop", name], capture_output=True, text=True, timeout=30)

        return {
            "success": True,
            "stdout": container_id or start_result.stdout,
            "stderr": logs.stderr,
        }

