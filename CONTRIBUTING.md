# Contributing

Bug reports, ideas and pull requests are welcome.

## Report a mistake

[Open an issue](https://github.com/Ftoy99/opendrive_xml/issues/new/choose), best with a few lines of `.xodr` that show it. For a security problem, see [SECURITY.md](SECURITY.md).

## Change something

For a new feature, open an issue first, so that nobody works for nothing.

1. Install the Blood version that `workspace.blood` names: `blood toolchain install X.Y.Z`.
2. Make a branch. One pull request is one topic.
3. Run what GitHub runs too:

   ```sh
   blood check
   blood lint
   blood test
   blood run town.main -- examples/town.xodr
   ```
4. Add a line to `CHANGELOG.md` if people who use the package will notice the change. If it breaks their code, say what they have to change.
5. Open the pull request. It can be merged when `tests passed` is green, and becomes one commit on `master`.

## What fits

- **No files, no network.** The package takes text and gives data (`caps: []`). Only its tests read files.
- **No new dependencies** other than Blood's own.
- **Files are not trusted.** Bad input gives an `Error`, never a crash, an endless loop or endless memory.
- **Never a guess.** What is not used is counted in `skipped`.
- **Both sides of the road.** A mirrored file with `LHT` must give the mirrored map. Most tests check that.
- **Units:** metres, radians and m/s, as in OpenDRIVE. In the lane map they are in the names.
- **Every public name has a comment** that says what it does and where its limits are.
- **Tests** show the case that was wrong or is new.
- **No copied code** from projects with another licence, and no maps made by others in the repository. Invent a small one.

How the parts fit together: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). What is read and what is not: [docs/OPENDRIVE.md](docs/OPENDRIVE.md). What is planned: [docs/ROADMAP.md](docs/ROADMAP.md).
