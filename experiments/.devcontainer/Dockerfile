############################################################
################### Dockerfile for Python ##################
############################################################

# |---------------------- Environment ---------------------|
ARG BASE_IMAGE=python
ARG BASE_RELEASE=3.14
ARG BASE_SIZE=slim

############################################################
# |---------------------- Base Image ----------------------|
FROM ${BASE_IMAGE}:${BASE_RELEASE}-${BASE_SIZE} AS base

# |----------------------- Packages -----------------------|
RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get clean

# |--------------------- Customization --------------------|
RUN apt-get update && \
    apt-get install -y git-lfs && \
    apt-get clean

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
ENV UV_SYSTEM_PYTHON=1
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

# |----------------------- Finalize -----------------------|
WORKDIR /workspace
############################################################