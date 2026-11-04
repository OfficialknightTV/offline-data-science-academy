# Academy release requirements

These release requirements were requested by the project owner.

- Every build/update must have a dated, versioned entry in `CHANGELOG.md`.
  Keep the entry factual and distinguish implemented changes from validation
  that is still pending. Include the changelog with downloadable build files.
- Keep the latest validated release for each platform easy to identify. Move
  superseded installers, build kits, previews and validation downloads into a
  separate `obsolete` folder, or remove only disposable generated files after
  their replacements have been verified. Retain recovery/history by default.
- For iOS releases, run `scripts/archive_obsolete_ios.ps1` after verifying the
  current IPA and build kit and saving their metadata/changelog. Its dry-run
  mode shows the exact archive plan.
- Archiving is for generated release artifacts. Preserve learner databases,
  workspaces, original artwork and source files. Check absolute source and
  destination paths before moving or deleting generated folders.
