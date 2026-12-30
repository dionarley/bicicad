{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  buildInputs = [
    pkgs.python313
    pkgs.python313Packages.pyside6
    pkgs.libGL
    pkgs.mesa
    pkgs.libxrender
    pkgs.libxrandr
    pkgs.libxi
    pkgs.libxcb
    pkgs.libxkbcommon
    pkgs.freetype
    pkgs.fontconfig
    pkgs.glib
    pkgs.gcc
    pkgs.make
  ];

  shellHook = ''
    export QT_QPA_PLATFORM=xcb
    export PYTHONPATH="${toString ./src}:${PYTHONPATH:-}"
  '';
}
