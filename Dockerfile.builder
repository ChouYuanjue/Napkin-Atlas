# Provisioning can access the network. Builder execution is offline (Compose network_mode: none).
# Official nixos/nix:2.28.4 multi-platform manifest digest, verified from Docker Registry.
FROM nixos/nix:2.28.4@sha256:85169a7ff4ac6928b70b15ced20c74770e07e8fbc7f97e92f64c1fca47ea9486
WORKDIR /opt/napkin-builder
COPY scripts/builder-toolchain.nix ./toolchain.nix
RUN nix-build /opt/napkin-builder/toolchain.nix --out-link /opt/napkin-builder/toolchain --option max-jobs 1 --option cores 1
RUN /opt/napkin-builder/toolchain/bin/napkin-builder python -c "import fitz,lxml,bs4,PIL; print('Python renderer dependencies available')" \
    && /opt/napkin-builder/toolchain/bin/napkin-builder python --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder pandoc --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder pdflatex --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder latexmk --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder asy --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder biber --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder gs --version \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich keytheorems.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich translations.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich thmtools.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich standalone.cls \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich derivative.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich mathrsfs.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich tikz-cd.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich braket.sty \
    && /opt/napkin-builder/toolchain/bin/napkin-builder kpsewhich xy.sty
WORKDIR /workspace
ENTRYPOINT ["/opt/napkin-builder/toolchain/bin/napkin-builder"]
CMD ["python", "scripts/napkin_pipeline.py", "build", "--mode", "full-tex", "--upstream", "/upstream", "--jobs", "1"]
