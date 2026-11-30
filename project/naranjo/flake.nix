{
  description = "Logistics planning project environment";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { nixpkgs, ... }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in {
      devShells = forAllSystems (pkgs:
        let
          pyperplan = pkgs.python3Packages.buildPythonPackage {
            pname = "pyperplan";
            version = "2.1";
            pyproject = true;
            src = pkgs.fetchPypi {
              pname = "pyperplan";
              version = "2.1";
              sha256 = "3754d7008d279392a8f0f8aea6da3cd0bdc03613297ddb06e33e0a983c2fbf9e";
            };
            build-system = [ pkgs.python3Packages.setuptools ];
            pythonImportsCheck = [ "pyperplan" ];
          };
        in {
          default = pkgs.mkShell {
            packages = [ (pkgs.python3.withPackages (ps: [
              pyperplan ps.pytest ps.numpy ps.pandas ps.matplotlib ps.requests
            ])) ];
          };
        });
    };
}
