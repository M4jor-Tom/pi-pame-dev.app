{
  description = "pi coding agent, pre-loaded with the pi-pame-dev profile";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    skills-library = {
      url = "github:M4jor-Tom/skills-library";
      flake = false;
    };
    systems.url = "github:nix-systems/default";
  };

  outputs =
    { self
    , nixpkgs
    , skills-library
    , systems
    }:
    let
      inherit (nixpkgs) lib;
      eachSystem = f: lib.foldl' lib.recursiveUpdate { } (map f (import systems));

      catalog = builtins.fromJSON (builtins.readFile "${skills-library}/catalog.json");
      mkManifest = pkgs: { profile, settings ? { }, files ? { } }:
        let
          ids = if profile == null then builtins.attrNames catalog else import ./skills.nix catalog;
          sources = import ./sources.nix { inherit pkgs catalog ids; library = skills-library; };
          native = import ./extensions.nix { inherit pkgs sources; };
          validator = pkgs.python3.withPackages (ps: [ ps.jsonschema ]);
        in
        pkgs.writeTextFile {
          name = "skills-manifest.json";
          text = builtins.toJSON {
            inherit profile sources;
            settings = settings // lib.optionalAttrs (profile != null) { inherit (native) packages; };
            files = files // lib.optionalAttrs (profile != null) native.files;
            origins = lib.genAttrs ids (id: catalog.${id});
          };
          checkPhase = ''
            ${validator}/bin/python3 - <<'PY'
            import json, jsonschema
            from pathlib import Path
            def unique(pairs):
                if len(dict(pairs)) != len(pairs):
                    raise ValueError('duplicate catalog key')
                return dict(pairs)
            root = Path('${skills-library}')
            jsonschema.validate(json.loads((root / 'catalog.json').read_text(), object_pairs_hook=unique),
                                json.loads((root / 'catalog.schema.json').read_text()))
            PY
          '';
        };

      overlay = final: prev: {
        pi-pame-dev = final.callPackage ./package.nix {
          profileName = "pi-pame-dev";
          mkManifest = mkManifest final;
        };
        skills-manager-cli = final.callPackage ./skills-manager.nix { };
      };
    in
    eachSystem
      (system:
      let
        pkgs = import nixpkgs {
          inherit system;
          overlays = [ overlay ];
        };
        fullManifest = mkManifest pkgs { profile = null; };
        stub = pkgs.pi-pame-dev.override {
          pi-coding-agent = pkgs.writeShellScriptBin "pi" ''
            exec python3 - "$@" <<'PY'
            import fcntl, json, os, sys
            import sibling
            assert sibling.value == 42
            with open(os.path.expanduser('~/.skills-manager/pi-profiles.lock')) as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            assert 'PI_CODING_AGENT_SESSION_DIR' not in os.environ
            print(json.dumps([os.environ['PI_CODING_AGENT_DIR'], os.getcwd(), sys.argv[1:]]))
            PY
          '';
        };
        importLibrary = pkgs.writeShellApplication {
          name = "import-library";
          runtimeInputs = [ pkgs.python3 pkgs.skills-manager-cli ];
          text = ''
            python3 ${./profile.py} ${fullManifest}
          '';
        };
      in
      {
        packages.${system} = {
          default = pkgs.pi-pame-dev;
          inherit (pkgs) pi-pame-dev skills-manager-cli;
        };

        checks.${system} = {
          skills-manager = pkgs.runCommand "skills-manager-contract"
            { nativeBuildInputs = [ pkgs.jq ]; } ''
            bash ${./tests/manager.sh} ${lib.getExe pkgs.skills-manager-cli}
            touch "$out"
          '';

          launch = pkgs.runCommand "profile-launch-test"
            { nativeBuildInputs = [ pkgs.python3 pkgs.skills-manager-cli pkgs.nodejs pkgs.rtk ]; } ''
            export HOME="$TMPDIR/home" PI_STUB=${lib.getExe stub}
            mkdir "$HOME"
            cp ${./profile.py} profile.py
            cp -r ${./tests} tests
            cp -r ${./extensions} extensions
            node --test 'tests/*.test.ts'
            python3 -m unittest discover -s tests -p test_launch.py
            touch "$out"
          '';

          profile = pkgs.runCommand "profile-test"
            { nativeBuildInputs = [ pkgs.python3 pkgs.skills-manager-cli ]; } ''
            cp ${./profile.py} profile.py
            mkdir tests
            cp ${./tests/test_profile.py} tests/test_profile.py
            python3 -m unittest discover -s tests -p test_profile.py
            touch "$out"
          '';
        };

        apps.${system} = {
          import-library = {
            type = "app";
            program = lib.getExe importLibrary;
            meta.description = "Install the pinned skills catalog without deploying it";
          };
          default = {
            type = "app";
            program = "${pkgs.pi-pame-dev}/bin/pi-pame-dev";
            meta.description = "pi coding agent running the pi-pame-dev profile";
          };
          pi-pame-dev = {
            type = "app";
            program = "${pkgs.pi-pame-dev}/bin/pi-pame-dev";
            meta.description = "pi coding agent running the pi-pame-dev profile";
          };
        };

        devShells.${system}.default = pkgs.mkShell {
          buildInputs = with pkgs; [ nixpkgs-fmt ];
        };
      }) // {
      overlays.default = overlay;
    };
}
