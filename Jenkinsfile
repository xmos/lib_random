// This file relates to internal XMOS infrastructure and should be ignored by external users

@Library('xmos_jenkins_shared_library@v0.57.0') _

getApproval()
pipeline {

    agent none

    parameters {
        string(
            name: 'TOOLS_VERSION_XS',
            defaultValue: '15.3.1',
            description: 'XTC tools version'
        )
        string(
            name: 'XMOSDOC_VERSION',
            defaultValue: 'v8.1.2',
            description: 'xmosdoc version'
        )
        string(
            name: 'INFR_APPS_VERSION',
            defaultValue: 'v4.0.0',
            description: 'The infr_apps version'
        )
    }

    options {
        skipDefaultCheckout()
        timestamps()
        buildDiscarder(xmosDiscardBuildSettings(onlyArtifacts = false))
    }

    stages {
        stage('🏗️ Build & Test') {
            parallel {
                stage('🏗️ Build and sim tests') {
                    agent { label 'x86_64 && linux && documentation' }
                    stages {
                        stage('Checkout') {
                            steps {
                                println "Stage running on ${env.NODE_NAME}"
                                script {
                                    def (server, user, repo) = extractFromScmUrl()
                                    env.REPO_NAME = repo
                                }
                                dir(REPO_NAME) {
                                    checkoutScmShallow()
                                }
                            }
                        }

                        stage('Examples build') {
                            steps {
                                withTools(params.TOOLS_VERSION_XS) {
                                    dir("${REPO_NAME}/examples") {
                                        xcoreBuild()
                                    }
                                }
                            }
                        }

                        stage('Repo checks') {
                            steps {
                                warnError("Repo checks failed") {
                                    runRepoChecks(repo_dir: "${WORKSPACE}/${REPO_NAME}", infr_apps_version: params.INFR_APPS_VERSION)
                                }
                            }
                        }

                        stage('Doc build') {
                            steps {
                                dir(REPO_NAME) {
                                    buildDocs(xmosdocVersion: params.XMOSDOC_VERSION)
                                }
                            }
                        }

                        stage('Sim tests') {
                            steps {
                                dir("${REPO_NAME}/tests") {
                                    withTools(params.TOOLS_VERSION_XS) {
                                        createVenv(reqFile: "requirements.txt")
                                        withVenv {
                                            xcoreBuild(archiveBins: false)
                                            sh "pytest -k _xsim -vv -n auto --junitxml=pytest_result.xml"
                                        }
                                    }
                                }
                            }
                            post {
                                always {
                                    junit "${REPO_NAME}/tests/**/pytest_*.xml"
                                }
                            }
                        }

                        stage("Archive sandbox") {
                            steps {
                                archiveSandbox(REPO_NAME)
                            }
                        }
                    }
                    post {
                        cleanup {
                            xcoreCleanSandbox()
                        }
                    }
                } // stage Build and test

                stage('🏗️ Build and hardware tests') {
                    agent { label 'xcore.ai' }
                    stages {
                        stage('Checkout') {
                            steps {
                                println "Stage running on ${env.NODE_NAME}"
                                script {
                                    def (server, user, repo) = extractFromScmUrl()
                                    env.REPO_NAME = repo
                                }
                                dir(REPO_NAME) {
                                    checkoutScmShallow()
                                    sh 'git submodule update --init --recursive --depth 1'
                                 }
                            }
                        }
                        stage('Build Analysis SW') {
                            steps {
                                dir(REPO_NAME) {
                                    script {
                                        // Run the analyser with this same runtime; XTAG stays on the host.
                                        env.LIB_RANDOM_ANALYSER_IMAGE = sh(
                                            script: 'docker build --quiet .',
                                            returnStdout: true
                                        ).trim()
                                        docker.image(env.LIB_RANDOM_ANALYSER_IMAGE).inside {
                                            dir('submodules/SP800-90B_EntropyAssessment/cpp') {
                                                sh 'make iid'
                                            }
                                        }
                                    }
                                }
                            }
                        }

                        stage('Verif HW random') {
                            steps {
                                dir("${REPO_NAME}/tests") {
                                    withTools(params.TOOLS_VERSION_XS) {
                                        createVenv(reqFile: "requirements.txt")
                                        withVenv {
                                            xcoreBuild(archiveBins: false)
                                            // withXTAG needs xtagctl, which is internal to XMOS, so it
                                            // is not in the public tests/requirements.txt
                                            sh "pip install git+ssh://git@github0.xmos.com/xmos-int/xtagctl.git@v3.0.0"
                                            withXTAG(["XCORE-AI-EXPLORER"]) { xtagIds ->
                                                sh "pytest -k _hw -vv -s test_hw.py --adapter-id ${xtagIds[0]} --junitxml=pytest_result.xml"
                                            }
                                        }
                                    }
                                }
                            }
                            post {
                                always {
                                    junit "${REPO_NAME}/tests/**/pytest_*.xml"
                                }
                            }
                        }

                        stage("Archive sandbox") {
                            steps {
                                archiveSandbox(REPO_NAME)
                            }
                        }
                    }
                    post {
                        cleanup {
                            xcoreCleanSandbox()
                        }
                    }
                } // stage Test HW
            } // parallel
        }

        stage('🚀 Release') {
            when {
                expression { triggerRelease.isReleasable() }
            }
            steps {
                triggerRelease()
            }
        }
    } // stages
} // pipeline
