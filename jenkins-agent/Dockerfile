FROM docker:cli AS docker-cli

FROM jenkins/inbound-agent:latest-jdk21

USER root

COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker-cli /usr/local/libexec/docker/cli-plugins /usr/local/libexec/docker/cli-plugins
COPY entrypoint.sh /usr/local/bin/jenkins-agent-secret-entrypoint

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/* \
    && sed -i 's/\r$//' /usr/local/bin/jenkins-agent-secret-entrypoint \
    && chmod 0755 /usr/local/bin/jenkins-agent-secret-entrypoint

ENV DOCKER_HOST=unix:///var/run/docker.sock
ENV JENKINS_SECRET_FILE=/run/secrets/jenkins-agent-secret

ENTRYPOINT ["/usr/local/bin/jenkins-agent-secret-entrypoint"]

USER jenkins
