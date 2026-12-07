pipeline {
    agent {
        label 'docker-agent'
    }

    parameters {
        booleanParam(
            name: 'FAIL_HEALTHCHECK',
            defaultValue: false,
            description: 'Start the container in intentional health-failure mode'
        )
    }

    environment {
        IMAGE_NAME = 'automated-deployment-detection'
        CONTAINER_NAME = 'automated-deployment-app'
        APP_PORT = '5000'
        HOST_PORT = '5000'
        HEALTH_URL = 'http://host.docker.internal:5000/health'
    }

    stages {
        stage('Checkout source code') {
            steps {
                checkout scm
            }
        }

        stage('Prepare logs and reports') {
            steps {
                sh 'mkdir -p logs reports'
                sh 'rm -f logs/*.log logs/*.txt reports/*'
            }
        }

        stage('Build Docker image') {
            steps {
                sh(script: '''#!/usr/bin/env bash
                    set -euo pipefail
                    docker build -t "${IMAGE_NAME}:latest" . 2>&1 | tee logs/docker-build.log
                '''
                )
            }
        }

        stage('Deploy Docker container') {
            steps {
                sh '''
                    set -e
                    docker rm -f "${CONTAINER_NAME}" >/dev/null 2>&1 || true

                    if [ "${FAIL_HEALTHCHECK}" = "true" ]; then
                        docker run -d --name "${CONTAINER_NAME}" \
                            -e FAIL_HEALTHCHECK=true \
                            -p "${HOST_PORT}:${APP_PORT}" \
                            "${IMAGE_NAME}:latest" 2>&1 | tee logs/docker-deploy.log
                    else
                        docker run -d --name "${CONTAINER_NAME}" \
                            -p "${HOST_PORT}:${APP_PORT}" \
                            "${IMAGE_NAME}:latest" 2>&1 | tee logs/docker-deploy.log
                    fi

                    docker ps --filter "name=${CONTAINER_NAME}" 2>&1 | tee -a logs/docker-deploy.log
                '''
            }
        }

        stage('Perform health checks') {
            steps {
                sh(script: '''#!/usr/bin/env bash
                    set -euo pipefail
                    python3 scripts/health_check.py "${HEALTH_URL}" 2>&1 | tee logs/health-check.log
                '''
                )
            }
        }

        stage('Detect failures') {
            steps {
                sh 'python3 scripts/detect_failure.py logs reports'
            }
        }
    }

    post {
        success {
            echo 'Deployment pipeline completed successfully.'
        }
        failure {
            echo 'Deployment failed. Running failure detection and preserving logs.'
            sh '''
                mkdir -p reports
                python3 scripts/detect_failure.py logs reports || true
            '''
        }
        always {
            sh '''
                docker rm -f "${CONTAINER_NAME}" >/dev/null 2>&1 || true
                docker ps --filter "name=${CONTAINER_NAME}" 2>&1 | tee -a logs/docker-cleanup.log || true
            '''
            archiveArtifacts artifacts: 'logs/**/*,reports/**/*', allowEmptyArchive: true
        }
    }
}
