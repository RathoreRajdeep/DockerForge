# DockerForge — AI-Powered Dockerfile Generator

An agentic AI tool that takes a public GitHub repository URL, analyzes the codebase, generates a Dockerfile, then **verifies** the result by running `docker build` and `docker run`. If the build fails, it retries (max 3) by asking the LLM to fix the Dockerfile using the build error.

## Architecture (high level)

```text
User (Streamlit UI)
        |
        v
DockerForgeAgent
  1) RepoAnalyzer.clone_and_scan()
  2) DockerfileGenerator.generate()
  3) DockerRunner.build()  -> docker build (capture stdout/stderr)
  4) Retry loop (up to 3): LLM fixes Dockerfile using error logs
  5) DockerRunner.run()    -> start container + verify running via docker inspect/logs
        |
        v
Final result (working Dockerfile + build/run logs)
```

## Tech stack

- **Frontend/UI:** Streamlit
- **Agent loop:** Python
- **LLM provider:** OpenAI `gpt-4o`
  - Chosen for strong reasoning/code editing capability and reliable Dockerfile generation.

## Requirements (local dev)

- Docker Engine installed
- Python 3.11+
- An LLM API key (OpenAI)

## Run DockerForge (recommended: via Docker)

### 1) Build the DockerForge app image

```bash
docker build -t dockerforge .
```

### 2) Run DockerForge

Mount the Docker socket so the agent inside the container can run `docker build` / `docker run`.

```bash
docker run --rm -it \
  -p 8501:8501 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -e OPENAI_API_KEY=your_openai_key_here \
  dockerforge
```

Then open: http://localhost:8501

## How it works (assignment flow)

1. **Accept GitHub URL** from the UI
2. **Clone + scan** repository file structure and key indicator files
3. **Generate Dockerfile** based on detected stack
4. **Run `docker build`** and capture stdout/stderr
5. If build fails, **retry up to 3 times**:
   - read the build error
   - prompt the LLM to return a corrected _raw Dockerfile_
6. **Run `docker run`** and verify:
   - container must reach `docker inspect {{.State.Status}} == running`
   - if it exits/crashes, logs are collected and reported as failure
7. **Display the final working Dockerfile** in the UI

## Environment variables

- `OPENAI_API_KEY` (required)

Optional:

- `DOCKERFORGE_PUSH_TO_HUB` (default: `false`)
  - Not required by the assignment. Publishing is disabled by default to avoid credential issues.
- `DOCKER_HUB_USER` / `DOCKER_HUB_TOKEN`
  - Only used if `DOCKERFORGE_PUSH_TO_HUB=true`.

## Known limitations / edge cases

- Apps that require external services (databases, message brokers) may fail the runtime verification unless the container starts standalone.
- If the repository has unusual build steps not detectable from sampled files, the LLM may require multiple retries.
- Some projects may expose services only after additional initialization; readiness is currently inferred from container running state (not HTTP health endpoints).

## Video / Screen recording

- TODO: add the 2–3 minute recording link demonstrating the tool working on a Medium-level test repo.
