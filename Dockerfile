FROM ocaml/opam:ubuntu-24.04-ocaml-4.13 AS build

USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    make m4 pkg-config \
    && rm -rf /var/lib/apt/lists/*

USER opam
WORKDIR /home/opam/marina

RUN opam install -y ocamlfind ounit2

COPY --chown=opam:opam . .

SHELL ["/bin/bash", "-lc"]
RUN eval $(opam env) && make
RUN eval $(opam env) && make test

FROM python:3.12-slim AS runtime

RUN useradd --create-home marina
USER marina
WORKDIR /home/marina

COPY --from=build /home/opam/marina/marina /usr/local/bin/marina
COPY --chown=marina:marina server.py .

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

ENTRYPOINT ["python3", "server.py"]
