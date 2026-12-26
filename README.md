# CloudDrive2 Unlimited (Linux x86_64 · v1.2.4)

Patches the official **CloudDrive2 1.2.4 (Build 26-12-16 11:51:16, linux-x86_64)** binary so that its local subscription/capability checks always return the unlimited state, then repackages the official `cloudnas/clouddrive2` image. The image is built and published by **GitHub Actions** to **GitHub Container Registry (GHCR)**.

- Official binary: `64,118,832` bytes, SHA-256 `7bc91b0699ad009f47b30d31f740fea679b1deebf0673d4c5ac2a0fbb8ca6b1f`
- Patched binary: `64,118,832` bytes, SHA-256 `6726da9cb82a686c916e12a142f9eb768236b3215aae2aa6cd05f469ba40507a`
- Upstream image pin: `cloudnas/clouddrive2@sha256:180e9428deea26faab8e0b0b09d49e9d3d7d2ecd4592fdf87901ca7003e1a175`
- Result image: `ghcr.io/invoker-kael/clouddrive2-unlimited:latest`

## What is patched

The patch is a byte-for-byte in-place rewrite of the official binary; file size is unchanged. Full original/patched bytes and offsets are in [`patches/patch_table.json`](patches/patch_table.json).

| # | Role | v1.2.4 file offset | Patch |
|---:|---|---:|---|
| 1 | Licence / expiry check | `0xa19971` | `xor eax,eax; ret` (always false) |
| 2 | Quota query: cloud storages | `0xa38916` | `xor eax,eax; mov edx,0x7fffffff; ret` → `(0, u32::MAX)` |
| 3 | Quota query: mount points | `0xa38bb2` | same → `(0, u32::MAX)` |
| 4 | Quota query: backup tasks | `0xa39934` | same → `(0, u32::MAX)` |
| 5–13 | Nine capability checks (media server, App Pro, archive folders, file encryption, fast transfer, notifications, rate limit, WebDAV user management, direct link, …) | `0xa198f4`, `0xa38e66`, `0xa3981e`, `0xa39a1f`, `0xa39d5e`, `0xa39ddb`, `0xa3a14a`, `0xa3a1c7`, `0xa3a49f` | `mov eax,1; ret` (always true) |
| 14 | Self-update path in `.rodata` | `0x33403ea` | `api/Versions/` → `xpi/Versions/` (`61`→`78`), blocks core self-update from overwriting the patch |

The capability functions were located in v1.2.4 by their call relationship to the licence checker: the checker is the common callee of the quota and capability wrappers. All 13 code sites are in the same membership cluster and match the corresponding v1.2.0 functions by call-site offset and function size. The image also sets `CLOUDDRIVE_MEDIA_SERVER=1` so the media-server subsystem is enabled at startup.

### Display layer (cosmetic)

`GetAccountStatus` is still answered by the upstream account service with the original `Basic / 基础会员` feature list — the binary patch does not alter the account record or that gRPC response. For the browser display, the image also injects a small script (`patch/cd_ui_patch.js`, adapted from the same public research repo) into the official `wwwroot/index.html`: it rewrites membership-page text such as `Basic / 基础会员` → `永久 Pro`, quota numbers → `不限`, and red disabled badges → green enabled styling. The stale precompressed `index.html.br`/`.gz` files are removed so the patched HTML is served. This layer is **display only**; actual capability enforcement is the 13 code patches above.

**Scope:** this unlocks the local entitlement checks. The upstream account service still sees the original account tier and is not modified; any capability that is enforced server-side is outside this patch. The image does not touch databases or credentials.

## Repository layout

- `Dockerfile` — multi-stage build: takes the pinned upstream image, copies the official binary into a Python build stage, runs `patch/cd2_unlock.py`, copies the patched binary back into the upstream image.
- `patch/cd2_unlock.py` — verifies SHA-256 and every original byte, applies the 14 patches, verifies the patched SHA-256.
- `patch/inject_ui.py`, `patch/cd_ui_patch.js` — inject the display-only membership-page script into `wwwroot/index.html`; the `#cdtoken` localStorage injector found in the reference script has been removed.
- `patches/patch_table.json` — offsets, original bytes, patched bytes.
- `.github/workflows/build.yml` — checkout → Buildx → GHCR login with `GITHUB_TOKEN` → build & push `latest` and `sha-<commit>` → pull image and verify the patched binary SHA-256.
- `deploy/` — deployment helper for the 192.168.2.10 Docker Compose host.

## Build & publish (GitHub Actions)

Push to `main` (or run the workflow manually from the Actions tab):

```
gh workflow run build-and-publish --repo invoker-kael/clouddrive2-unlimited
```

The workflow uses the built-in `GITHUB_TOKEN` (`permissions: packages: write`) and publishes:

- `ghcr.io/invoker-kael/clouddrive2-unlimited:latest`
- `ghcr.io/invoker-kael/clouddrive2-unlimited:sha-<commit-sha>`

## Local verification

```bash
python3 patch/cd2_unlock.py official/clouddrive /tmp/clouddrive.patched
sha256sum /tmp/clouddrive.patched
# 6726da9cb82a686c916e12a142f9eb768236b3215aae2aa6cd05f469ba40507a
```

## Deploying to 192.168.2.10

The host runs a Docker Compose project in `/data/appdata/docker-compose.yml` (`cd2` service). See [`deploy/README.md`](deploy/README.md) for the exact commands used. In short: backup the compose file, change only the `cd2` service `image:` to the GHCR image, then `docker compose up -d --no-deps cd2`. Keep `cd3` on the official image.

## Deployed state

On 2026-12-26 the image built by GitHub Actions run [`51879294569`](https://github.com/invoker-kael/clouddrive2-unlimited/actions/runs/51879294569) (commit `832a765`) was deployed to the `cd2` service on `192.168.2.10`:

- GHCR manifest digest: `sha256:e0e17a3caad5c624fb0ebb1bc49d2df256f23ddc12d934c4697336637f50a4e4`
- Image config ID: `sha256:86902c50fd03aebe10042bd3dbd1bc9e505592f68c2e32d9a7f8aa6afc8a62c5`
- Container state: `running`, health `healthy`, HTTP `200` on `127.0.0.1:19798`, runtime `CloudDrive2 1.2.4 Build 26-12-16 11:51:16`
- Binary inside the running container: SHA-256 `6726da9c…40507a`
- `index.html` is served uncompressed with `/cd_ui_patch.js` injected (HTTP 200, 8094 bytes; JS syntax checked)
- `cd3` remains on official `cloudnas/clouddrive2`, untouched
- Compose backup: `/data/appdata/docker-compose.yml.bak-cd2-unlimited-20261226-094242`

`GetAccountStatus` still reports the original server-side account tier/flags; the visual "永久 Pro" state is applied in the browser by the display-only script, while the local quota/licence/capability decisions are the binary patches.

## Credits

The patch strategy, v1.2.0 byte table and the basis of the display-only UI script come from the public research repository [`a7890888a-del/clouddrive2-unlocked`](https://github.com/a7890888a-del/clouddrive2-unlocked) (MIT). This repository ports the same 13 code patches and 1 `.rodata` patch to official v1.2.4, removes the reference script's `#cdtoken` localStorage hook, and builds a reproducible GitHub Actions pipeline around it. No third-party binary/image is used as a base: the build starts from the official upstream image and applies our own patch script.
