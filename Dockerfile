FROM python:3.12-slim AS artwork
WORKDIR /forest
COPY scripts/prepare_pixi.py scripts/
RUN python scripts/prepare_pixi.py

FROM node:26.15.1-slim AS web
WORKDIR /forest
COPY package.json package-lock.json tsconfig.json ./
RUN npm ci --ignore-scripts
COPY scripts/build.ts scripts/
COPY web/src web/src
RUN node scripts/build.ts

FROM python:3.12-slim AS kernel
RUN apt-get update && apt-get install -y --no-install-recommends git make ca-certificates \
    && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv==0.13.17
# Bonfires Memory Kernel v2.4.0, pinned to the commit behind the release tag.
# The build extra includes the matching pyfcg bridge.
RUN uv pip install --system --no-cache \
    'memory-kernel[build] @ git+https://github.com/Bonfires-ai/memory-kernel.git@ec2c3fd879035fbe4d311ff79009dd4c1387a0d2' \
    'https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl'
RUN python -c 'from importlib.metadata import version; assert version("memory-kernel") == "2.4.0"' && uv pip check --system
ENV MK_DATA_DIR=/opt/bonfires/mk-data
# The pinned data comes from outside hosts. mk setup verifies every sha256
# before placing a file and resumes cleanly, so a failed fetch can be retried.
RUN for wait in 20 60 0; do \
        mk setup --component fcg-go --component wordnet && break; \
        [ "$wait" -gt 0 ] || exit 1; echo "Retrying the kernel data in ${wait}s" >&2; sleep "$wait"; \
    done && rm -rf "$MK_DATA_DIR/.staging" && mk setup --check --component fcg-go --component wordnet
ENV MK_TURN_SPACY_MODEL=en_core_web_sm HF_HUB_OFFLINE=1
WORKDIR /forest

FROM kernel AS checked
COPY actions.py agents.py chronicle.py feedback.py game.py kernel_runtime.py language.py moderation.py stewardship.py provider.py residents.py server.py spark.py web_assets.py world.py ./
COPY test.py ./
COPY test/*.py ./test/
COPY scripts/*.py ./scripts/
RUN python -B test.py --kernel && rm test.py

FROM kernel AS game
COPY --from=checked /forest/*.py ./
COPY web/index.html web/play.md web/game.css ./web/
COPY --from=web /forest/web/*.mjs ./web/
COPY --from=artwork /forest/web/pixi.min.mjs ./web/
EXPOSE 8787
CMD ["python", "-u", "server.py"]
