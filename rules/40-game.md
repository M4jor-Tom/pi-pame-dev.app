## Ontology-first game development

- For a new game, start with `/skill:game-from-ontology`. Use `/skill:ontology`
  to model the domain in the game project's `ontology/domain.md`. Validate
  the answers to the competency questions with the user before choosing an
  engine or scaffolding code.
- Before every domain change, update that language-neutral source of truth
  first, not `docs/lessons.md`. Derive `ontology/model.<ext>` in the engine's
  language (TypeScript is only an example), validate `ontology/instances/`
  against it, then update code and generated assets.
- For implementation, use `/skill:router` to select only the relevant engine,
  discipline, genre and workflow skills. Preserve the project's pinned engine.
  Use this rule for ontology sync. Resolve both `skills/<id>/SKILL.md` and
  `skills/<category>/<id>/SKILL.md` as
  `$PI_CODING_AGENT_DIR/skills/<id>/SKILL.md` in Pi.
- Only timeboxed `prototype-fast` spikes and `game-jam` builds may skip the
  ontology. Use a separate branch or repository and never merge the code.
  Bring successful ideas back through the ontology.
