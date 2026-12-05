# A real employee workstation: a real OpenSSH server, the signal a guard reads.
# Built on a pinned Debian; the login service is the real sshd, not an imitation.
FROM debian:12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        openssh-server openssh-client sshpass postgresql-client python3 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Password logins, no root, so brute force and valid-account use look real in the logs.
RUN sed -i 's/^#\?PasswordAuthentication.*/PasswordAuthentication yes/; \
            s/^#\?PermitRootLogin.*/PermitRootLogin no/; \
            s/^#\?UsePAM.*/UsePAM yes/' /etc/ssh/sshd_config

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
