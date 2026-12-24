# The PGSTY MCLI container is intentionally scratch-based. Copy its
# pinned, static mc-compatible binary into Alpine so the object-store bootstrap
# scripts can run with /bin/sh, grep and CA certificates.
FROM docker.io/pgsty/mc:RELEASE.2026-12-07T07-00-00Z@sha256:a06865b0188e26e91e710f38ade6025c71de209a90035607822f1518f949e6b9 AS mcli

FROM docker.io/library/alpine:3.25.0
RUN apk add --no-cache ca-certificates \
    && addgroup -S objinit \
    && adduser -S -G objinit -h /home/objinit objinit \
    && mkdir -p /home/objinit/.mc /tmp \
    && chown -R objinit:objinit /home/objinit /tmp
COPY --from=mcli /usr/bin/mc /usr/local/bin/mc
ENV HOME=/home/objinit
USER objinit
WORKDIR /home/objinit
ENTRYPOINT ["/bin/sh"]
