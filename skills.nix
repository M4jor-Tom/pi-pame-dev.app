catalog:
let
  collection = name: builtins.filter (id: catalog.${id}.collection == name) (builtins.attrNames catalog);
  # Cursor state, cloud agents, bot routines or docs outside the skill tree.
  unsupported = [
    "automate-me"
    "create-verification-skill"
    "maintain-verification-skill"
    "make-bot-ui"
    "poteto-help"
    "recall"
    "reflect"
    "setup-pstack"
    "show-me-your-work"
    "swarm"
  ];
in
[
  "context7"
  "graphify"
  "llm-council"
  "markitdown"
  "playwright-cli"
  # The other official skill targets Claude Code. npm skills come from Pi.
  "frontend-design"
] ++ collection "ponytail" ++ collection "ui-ux-pro-max"
++ builtins.filter (id: !(builtins.elem id unsupported)) (collection "pstack")
++ collection "gamedev" ++ [ "ontology" "game-from-ontology" ]
