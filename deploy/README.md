# Deploying to 192.168.2.10

The existing `cd2` container is managed by the Compose project in `/data/appdata/docker-compose.yml` (service `cd2`, container name `cd2`, port `19798`). `cd3` (`19799`) must stay on the official image.

## 1. Get the published image

```bash
# GitHub CLI is already authenticated on this host as invoker-kael.
gh auth token | docker login ghcr.io -u invoker-kael --password-stdin
docker pull ghcr.io/invoker-kael/clouddrive2-unlimited:latest
docker run --rm --entrypoint /bin/sh ghcr.io/invoker-kael/clouddrive2-unlimited:latest \
  -c 'sha256sum /clouddrive/clouddrive'
# expected: 6726da9cb82a686c916e12a142f9eb768236b3215aae2aa6cd05f469ba40507a  /clouddrive/clouddrive
```

## 2. Point only the `cd2` service at the new image

```bash
cp -a /data/appdata/docker-compose.yml /data/appdata/docker-compose.yml.bak-cd2-unlimited-$(date +%Y%m%d-%H%M%S)
# Change ONLY the image line inside the `cd2:` service from:
#   image: cloudnas/clouddrive2
# to:
#   image: ghcr.io/invoker-kael/clouddrive2-unlimited:latest
# Keep cd3's image as cloudnas/clouddrive2.
docker compose -f /data/appdata/docker-compose.yml up -d --no-deps cd2
```

The Compose definition keeps the existing data mount `/data/appdata/cd2:/root/Waytech/CloudDrive2`, `/data/video`, `/data/cd2mount:/mount`, `/mnt/pve-backup` (ro), `/dev/fuse`, privileged mode and the `19798` port mapping. No application data is migrated or deleted.

## 3. Verify

```bash
docker inspect -f '{{.Config.Image}} {{.Image}} {{.State.Status}}' cd2
docker ps --filter name=cd2
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:19798/   # 200
docker exec cd2 sha256sum /clouddrive/clouddrive
```

## Rollback

```bash
cp -a /data/appdata/docker-compose.yml.bak-cd2-unlimited-<timestamp> /data/appdata/docker-compose.yml
docker compose -f /data/appdata/docker-compose.yml up -d --no-deps cd2
```

The official image `cloudnas/clouddrive2@sha256:180e9428…` stays cached on the host, and the appdata directory was never changed by the image swap.
