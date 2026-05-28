# DockerForge - Implementation TODO

- [ ] Update `app/docker_runner.py`
  - [ ] Make Docker Hub push optional (default OFF)
  - [ ] Remove hard dependency on DOCKER_HUB credentials
  - [ ] Implement real container verification (inspect status + logs on failure)

- [ ] Update `app/agent.py`
  - [ ] Improve retry/fix prompt by re-including repo analysis context

- [ ] Update `README.md`
  - [ ] Add architecture explanation/diagram
  - [ ] Add full setup instructions
  - [ ] Document LLM provider + why
  - [ ] Add limitations/edge cases
  - [ ] Add section for recording/video link

- [x] Run quick sanity tests
  - [x] Syntax compile check: `python -m py_compile ...`
  - [ ] `docker build -t dockerforge .` (requires Docker installed)
  - [ ] `docker run ...` (with mounted docker socket) and exercise UI flow
