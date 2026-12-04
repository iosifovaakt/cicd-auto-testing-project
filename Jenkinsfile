pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install') {
            steps {
                sh 'python3 -m venv .venv && . .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt'
            }
        }

        stage('Test') {
            steps {
                sh '. .venv/bin/activate && pytest -v'
            }
        }

        stage('Docker Build') {
            steps {
                sh 'docker build -t cicd-task-manager:1.0 .'
            }
        }
    }

    post {
        success {
            echo 'SUCCESS: tests passed and Docker image was built.'
        }
        failure {
            echo 'FAILURE: pipeline stopped because one of the stages failed.'
        }
    }
}
