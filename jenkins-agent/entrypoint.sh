#!/bin/sh
set -eu

secret_file="${JENKINS_SECRET_FILE:?JENKINS_SECRET_FILE is required}"
if [ ! -r "$secret_file" ]; then
    printf '%s\n' "Jenkins agent secret file is not readable." >&2
    exit 1
fi

JENKINS_SECRET="$(cat "$secret_file")"
if [ -z "$JENKINS_SECRET" ]; then
    printf '%s\n' "Jenkins agent secret file is empty." >&2
    exit 1
fi

export JENKINS_SECRET
unset JENKINS_SECRET_FILE
exec /usr/local/bin/jenkins-agent "$@"
