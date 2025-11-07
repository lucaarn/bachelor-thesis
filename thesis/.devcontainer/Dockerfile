############################################################
################### Dockerfile for LaTeX ###################
############################################################

# |---------------------- Environment ---------------------|
ARG BASE_IMAGE=texlive/texlive
ARG BASE_RELEASE=latest
ARG BASE_SIZE=full
ARG BASE_FLAVOR=src

############################################################
# |---------------------- Base Image ----------------------|
FROM ${BASE_IMAGE}:${BASE_RELEASE}-${BASE_SIZE}-${BASE_FLAVOR} AS base

# |----------------------- Packages -----------------------|
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get clean

RUN tlmgr update --self --all

# |--------------------- Customization --------------------|
RUN apt-get update && \
    apt-get install -y git-lfs && \
    apt-get clean

# |----------------------- Finalize -----------------------|
WORKDIR /workspace
ENTRYPOINT [ "/bin/zsh" ]
############################################################
