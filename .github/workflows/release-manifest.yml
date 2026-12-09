# .github/workflows/release-manifest.yml
# Publishing an official luc_kodi build from 2.0.50 on: create a Release in luc_repo with the tag
# v<version> (v2.0.50), attach plugin.video.luc_kodi-<version>.zip and press "Publish release".
# Nothing else: this workflow then
#   1. downloads that zip from the release and checks it (luc_kodi, version = tag, file name);
#   2. builds luc_kodi_update.json from it (version, sha256 and size of THAT zip, and the first
#      section of its changelog.txt) and attaches it to the release, where the updater of 2.0.50
#      and later reads it (releases/latest/download/luc_kodi_update.json);
#   3. writes the same manifest, with the full address of the zip, to luc_kodi_update.json on main,
#      which is what the updater of 2.0.49 and older reads (raw.githubusercontent.com).
# A pre-release (a test build) gets its manifest attached, but neither "latest" nor main change,
# so no user is offered it. An older version never replaces a newer one on main.
# To run it again for a release: Actions > Release manifest > Run workflow, with its tag.
name: Release manifest

on:
  release:
    types: [published]
  workflow_dispatch:
    inputs:
      tag:
        description: 'Tag of the release (v2.0.50)'
        required: true

permissions:
  contents: write

concurrency:
  group: release-manifest
  cancel-in-progress: false

jobs:
  manifest:
    runs-on: ubuntu-latest
    env:
      GH_TOKEN: ${{ github.token }}
      TAG: ${{ github.event.release.tag_name || github.event.inputs.tag }}
    steps:
      - name: Check out without downloading the zips
        uses: actions/checkout@v5
        with:
          ref: main
          fetch-depth: 1
          filter: blob:none
          lfs: false
          sparse-checkout: |
            /luc_kodi_update.json
            /.github/scripts/
          sparse-checkout-cone-mode: false

      - name: Download the zip of the release
        run: |
          mkdir -p _release
          gh release download "$TAG" --repo "$GITHUB_REPOSITORY" --pattern 'plugin.video.luc_kodi-*.zip' --dir _release
          ls -l _release
          test "$(ls _release/*.zip | wc -l)" = 1 || { echo "::error::the release must have exactly one plugin.video.luc_kodi-<version>.zip"; exit 1; }

      - name: Build the manifests
        run: |
          python3 .github/scripts/release_manifest.py _release/*.zip "$TAG" "$(date -u +%F)" _release/luc_kodi_update.json _root_manifest.json

      - name: Attach the manifest to the release
        run: gh release upload "$TAG" _release/luc_kodi_update.json --repo "$GITHUB_REPOSITORY" --clobber

      - name: Update luc_kodi_update.json on main
        run: |
          PRE=$(gh release view "$TAG" --repo "$GITHUB_REPOSITORY" --json isPrerelease --jq .isPrerelease)
          if [ "$PRE" = "true" ]; then echo "pre-release: main is left alone"; exit 0; fi
          python3 - <<'PY'
          import json, sys
          def key(v): return tuple(int(p) if p.isdigit() else 0 for p in str(v).split('.'))
          new = json.load(open('_root_manifest.json', encoding='utf-8'))
          try: old = json.load(open('luc_kodi_update.json', encoding='utf-8'))
          except (OSError, ValueError): old = {}
          if old and key(old.get('version')) > key(new['version']):
              print('main has %s, newer than %s: left alone' % (old.get('version'), new['version']))
              sys.exit(0)
          open('luc_kodi_update.json', 'w', encoding='utf-8').write(open('_root_manifest.json', encoding='utf-8').read())
          PY
          if git diff --quiet -- luc_kodi_update.json; then echo "luc_kodi_update.json already up to date"; exit 0; fi
          git config user.name "github-actions[bot]"
          git config user.email "41898729+github-actions[bot]@users.noreply.github.com"
          git add luc_kodi_update.json
          git commit -m "luc_kodi $TAG: luc_kodi_update.json from the release"
          git push origin HEAD:main
