FROM python:3.12-slim AS artwork
WORKDIR /forest
COPY scripts/prepare_pixi.py scripts/
RUN python scripts/prepare_pixi.py

FROM python:3.12-slim AS kernel
RUN apt-get update && apt-get install -y --no-install-recommends git make ca-certificates \
    && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv
# Bonfires Memory Kernel v2.4.0, pinned to the commit behind the release tag.
# The build extra includes the matching pyfcg bridge.
RUN uv pip install --system --no-cache \
    'memory-kernel[build] @ git+https://github.com/Bonfires-ai/memory-kernel.git@ec2c3fd879035fbe4d311ff79009dd4c1387a0d2' \
    'https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl'
RUN python -c 'from importlib.metadata import version; assert version("memory-kernel") == "2.4.0"' && uv pip check --system
ENV MK_DATA_DIR=/opt/bonfires/mk-data
RUN mk setup --component fcg-go --component wordnet
ENV MK_TURN_SPACY_MODEL=en_core_web_sm HF_HUB_OFFLINE=1
WORKDIR /forest

FROM kernel AS game
COPY actions.py agents.py chronicle.py feedback.py game.py kernel_runtime.py language.py moderation.py stewardship.py provider.py residents.py server.py spark.py web_assets.py world.py ./
RUN --mount=type=bind,source=test.py,target=/forest/test.py \
    --mount=type=bind,source=test,target=/forest/test \
    --mount=type=bind,source=scripts,target=/forest/scripts \
    python -B test.py --kernel
COPY web/index.html web/play.md web/game.css web/*.mjs ./web/
COPY --from=artwork /forest/web/pixi.min.mjs ./web/
EXPOSE 8787
CMD ["python", "-u", "server.py"]
