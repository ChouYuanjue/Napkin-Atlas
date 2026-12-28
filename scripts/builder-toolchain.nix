# Upstream's pinned flake.lock nixpkgs node (rev fdc7b8f7b30fdbedec91b71ed82f36e1637483ed).
# Keep this in sync with upstream.lock.json when reviewing a new source pin.
let
  nixpkgs = builtins.fetchTarball {
    url = "https://releases.nixos.org/nixpkgs/nixpkgs-26.05pre968305.fdc7b8f7b30f/nixexprs.tar.xz";
    sha256 = "sha256-WLxi1vfcykjq9Yb2umqBJs6lVM6MpV2tXfcrAjroxUk=";
  };
  pkgs = import nixpkgs {};
  # Exact upstream flake.nix list from #365 onward.
  sourceTexPackages = [
    "amsmath" "answers" "asymptote" "biber" "biblatex" "braket"
    "capt-of" "cleveref" "etoolbox" "hyperref" "keytheorems" "latexmk" "mathtools"
    "mdframed" "microtype" "minitoc" "multirow" "needspace" "pdfcol"
    "prerex" "relsize" "scheme-medium" "stmaryrd" "tcolorbox"
    "tikz-cd" "tikzfill" "tkz-graph" "todonotes" "translations" "ulem" "wasysym"
    "wrapfig" "xcolor" "xpatch" "xypic" "zref"
  ];
  # Keep the pinned 905d550 edition reproducible in the same builder.
  legacyTexPackages = [ "thmtools" ];
  # Additional packages used by the website's standalone TeX fragment compiler.
  rendererTexPackages = [ "standalone" "derivative" ];
  packages = pkgs.lib.unique (sourceTexPackages ++ legacyTexPackages ++ rendererTexPackages);
  tex = pkgs.texlive.combine (builtins.listToAttrs (map (name: {
    inherit name;
    value = builtins.getAttr name pkgs.texlive;
  }) packages));
  python = pkgs.python312.withPackages (ps: [
    ps.pymupdf ps.lxml ps.beautifulsoup4 ps.pillow
  ]);
  # Upstream native buildInputs (Asymptote, Biber, Ghostscript, combined TeX)
  # plus local semantic converter and PDF inspection tools. Nix wrappers retain
  # their package-relative libraries and TEXMF search paths.
  tools = [
    pkgs.asymptote pkgs.biber pkgs.ghostscript tex pkgs.pandoc python
    pkgs.poppler-utils pkgs.git pkgs.coreutils pkgs.findutils
    pkgs.gnugrep pkgs.gnused pkgs.gawk pkgs.gnumake pkgs.perl pkgs.bash
    pkgs.gnutar pkgs.gzip pkgs.which
  ];
in pkgs.writeShellScriptBin "napkin-builder" ''
  export PATH="${pkgs.lib.makeBinPath tools}"
  export TZ=UTC LANG=C.UTF-8 PYTHONUTF8=1 PYTHONNOUSERSITE=1 PIP_NO_INDEX=1
  export HOME="${"$"}{HOME:-/tmp/napkin-builder-home}"
  mkdir -p "$HOME"
  exec "$@"
''
