# Building both editions

Launch vanilla Java Edition 26.4.1 once with the official launcher to install the client and libraries. Use Python 3.10 or newer and Java 25. Run these commands from the repository root.

~~~sh
python build.py
python build.py test
~~~

The first command writes both releases to `build/`. The second builds and runs the checks. Use `python build.py pack` for the data pack alone, which only needs Python and the installed client JAR. Use `python build.py mod` to compile Java and package the bundled rules.

If the launcher uses a custom folder or you have multiple Java versions, specify both paths.

~~~sh
python build.py test --minecraft "/path/to/.minecraft" --java "/path/to/java"
~~~

The first mod build downloads pinned compiler and loader dependencies and checks their SHA-256 hashes. The generator uses the Python standard library and the bundled catalog. Allow several GB of free memory for generation. The build caches the catalog by client and generator content. Pass `--force` to regenerate it.

## Where to make changes

- [Generator](generator/) defines Survival rules. [Export](generator/export.py) writes both editions and the mod’s display index.
- [Shared Java code](src/main/java/dev/fieldnotes/) contains the tree, notifications and gameplay integration. Start with `AtlasLayout.java` for control geometry and `Atlas.java` for input and drawing.
- [Resources](src/main/resources/) contain the loader manifests and Mixin configuration. Set the release version in [build.py](build.py).
- [Testing and save compatibility](docs/testing.md) covers catalog IDs, release checks and in-game verification.
