# syntax=docker/dockerfile:1
# Upstream CloudDrive2 release: image id sha256:6b26cbb664b8..., built 2026-12-16.
ARG UPSTREAM=cloudnas/clouddrive2@sha256:180e9428deea26faab8e0b0b09d49e9d3d7d2ecd4592fdf87901ca7003e1a175

FROM ${UPSTREAM} AS upstream

FROM python:3.13-alpine AS patcher
WORKDIR /work
COPY patch /work/patch
COPY patches /work/patches
COPY --from=upstream /clouddrive/clouddrive /work/clouddrive
RUN python3 /work/patch/cd2_unlock.py /work/clouddrive
COPY --from=upstream /clouddrive/wwwroot/index.html /work/index.html
RUN python3 /work/patch/inject_ui.py /work/index.html

FROM ${UPSTREAM}
ENV CLOUDDRIVE_MEDIA_SERVER=1
COPY --from=patcher /work/clouddrive /clouddrive/clouddrive
COPY --from=patcher /work/index.html /clouddrive/wwwroot/index.html
COPY --from=patcher /work/patch/cd_ui_patch.js /clouddrive/wwwroot/cd_ui_patch.js
# The upstream server prefers precompressed index.html.br/.gz when present.
# Remove those two stale copies so the patched index.html is served instead.
RUN rm -f /clouddrive/wwwroot/index.html.br /clouddrive/wwwroot/index.html.gz
