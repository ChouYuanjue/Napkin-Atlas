"""Static source-builder contract and optional actual portable archive audit.

This test does not claim the Nix dependency closure has been built. It checks
the immutable upstream/toolchain contract and complete package inventory.
"""
from pathlib import Path
import argparse
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def text(path):
    return path.read_text(encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()

    lock = json.loads(text(args.upstream / "flake.lock"))["nodes"]["nixpkgs"]["locked"]
    upstream_recipe = text(args.upstream / "flake.nix")
    recipe = text(ROOT / "scripts/builder-toolchain.nix")
    assert lock["url"] in recipe and lock["narHash"] in recipe and lock["rev"] in recipe
    match = re.search(r"inherit\s*\(pkgs\.texlive\)\s*([\s\S]+?);", upstream_recipe)
    assert match, "Pinned upstream combined TeX package list missing"
    source_list = re.search(r"sourceTexPackages\s*=\s*\[([\s\S]+?)\];", recipe)
    assert source_list
    expected = set(match.group(1).split())
    actual = set(re.findall(r'"([^"]+)"', source_list.group(1)))
    legacy = re.search(r"legacyTexPackages\s*=\s*\[([\s\S]+?)\];", recipe)
    assert legacy and re.findall(r'"([^"]+)"', legacy.group(1)) == ["thmtools"]
    assert "sourceTexPackages ++ legacyTexPackages ++ rendererTexPackages" in recipe
    assert {"keytheorems", "translations"} <= actual and "thmtools" not in actual
    if "thmtools" in expected:
        actual = (actual - {"keytheorems", "translations"}) | {"thmtools"}
    assert actual == expected, (sorted(expected - actual), sorted(actual - expected))
    docker = text(ROOT / "Dockerfile.builder")
    assert re.search(r"^FROM nixos/nix:[\w.]+@sha256:[0-9a-f]{64}$", docker, re.M)
    for required in ("pdflatex", "latexmk", "asy", "biber", "gs", "pandoc", "kpsewhich keytheorems.sty",
                     "kpsewhich translations.sty", "kpsewhich thmtools.sty"):
        assert required in docker, required
    compose = text(ROOT / "compose.yml")
    assert 'profiles: ["build"]' in compose and "network_mode: none" in compose
    assert "target: /upstream" in compose and "read_only: true" in compose
    assert '"--mode", "full-tex"' in compose and '"--jobs", "1"' in compose
    runtime = text(ROOT / "Dockerfile")
    assert "COPY site ./site" in runtime and "COPY serve.py ." in runtime
    assert "texlive" not in runtime.lower() and "builder" not in runtime.lower()
    required = [
        "README.md", "LICENSE", "serve.py", "Dockerfile", "compose.yml",
        "Dockerfile.builder", "Dockerfile.builder.dockerignore", ".dockerignore",
        "upstream.lock.json", "docs/source-workflow.md",
        "scripts/builder-toolchain.nix", "scripts/napkin_pipeline.py",
        "scripts/acquire_author_asy.py", "scripts/source_compile.py",
    ]
    for name in required:
        assert (ROOT / name).is_file(), name
    result = {"exactUpstreamTexPackageCount": len(expected),
              "nixpkgsRevision": lock["rev"], "nixpkgsHash": lock["narHash"],
              "builderConfigStatic": True, "fullBuilderImageBuiltByThisTest": False}
    if args.zip:
        with zipfile.ZipFile(args.zip) as z:
            members = set(z.namelist())
            assert len(members) == len(z.namelist())
            missing = ["NapkinAtlas/" + f for f in required if "NapkinAtlas/" + f not in members]
            assert not missing, missing
            assert not any(n.startswith(("NapkinAtlas/.build-cache/", "NapkinAtlas/.upstream/",
                                         "NapkinAtlas/.git/", "NapkinAtlas/.test-tmp/")) for n in members)
            assert z.testzip() is None
            for n in required:
                assert z.read("NapkinAtlas/" + n) == (ROOT / n).read_bytes(), n
            result["portableMembers"] = len(members)
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
