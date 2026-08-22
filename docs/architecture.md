# Launcher strategy

## Official launcher through Proton

This is the recommended path after applying the patch.

Advantages:

1. Preserves the normal HorizonXI user interface.
2. Keeps account input in the launcher.
3. Uses the existing game prefix and installation.

Tradeoffs:

1. Launcher updates can replace the patched JavaScript bundle.
2. The optional offline queue fallback is specific to an unavailable launcher API.

## Steam or Faugus as a launcher container

Advantages:

1. Convenient desktop integration.
2. Easy Proton version selection.

Tradeoffs:

1. It does not correct Sandbox or Ashita generated configuration by itself.
2. It can obscure the actual loader command and prefix being used.

Use Steam or Faugus only after the underlying official launcher and prefix work. The supplied launch wrapper is easier to audit while diagnosing.

## Direct Ashita loader helper

Advantages:

1. Useful for isolating the loader from the launcher API.
2. Can prove that the game endpoint and runtime prefix work.

Tradeoffs:

1. It is not the requested normal HorizonXI launcher experience.
2. Handling credentials in a shell generated configuration is riskier.

The helper used during diagnosis is not required for normal operation and is intentionally not part of the portable default workflow.

## Installer implementation

The installer uses Python's standard library to parse an INI file and invoke the existing Bash wrappers.

Advantages over a single large Bash installer:

1. INI values are parsed as data instead of being evaluated as shell code.
2. Endpoint auto detection and path normalization are straightforward.
3. No third party Python package is required on Bazzite.

Tradeoffs:

1. Python 3 is required, although it is already present on a normal Bazzite desktop.
2. The actual Proton and launcher operations remain in Bash so they can be inspected and reused independently.
