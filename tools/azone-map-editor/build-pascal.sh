#!/bin/sh
set -eu
revision=09e3e30da33d21df02d515b6500156ac427de444
destination=${1:?Usage: sh build-pascal.sh NEW_DIRECTORY}
if [ -e "$destination" ]; then echo "Destination must not exist" >&2; exit 1; fi
command -v git >/dev/null
command -v bun >/dev/null
command -v node >/dev/null
[ "$(bun --version)" = "1.4.4" ] || { echo "Bun 1.4.4 required" >&2; exit 1; }
mkdir -p "$destination"
git init "$destination"
cd "$destination"
git remote add origin https://github.com/pascalorg/editor.git
git fetch --depth=1 origin "$revision"
git checkout --detach FETCH_HEAD
[ "$(git rev-parse HEAD)" = "$revision" ]
node -e 'const p=require("./apps/editor/package.json"); for(const n of ["editor","viewer","core","nodes"]) if(!p.dependencies["@pascal-app/"+n]) throw Error(n+" missing")'

# AZONE palette: override upstream UI tokens only; preserve geometry and viewer logic.
cat >> apps/editor/app/globals.css <<'AZONE_CSS'

/* AZONE warm graphite / matte gold */
:root {
  --background: #f2efea;
  --foreground: #302c27;
  --card: #faf8f4;
  --card-foreground: #302c27;
  --popover: #faf8f4;
  --popover-foreground: #302c27;
  --primary: #80633c;
  --primary-foreground: #ffffff;
  --secondary: #e5dfd5;
  --muted: #e5dfd5;
  --muted-foreground: #62594d;
  --accent: #e9dfcd;
  --accent-foreground: #403321;
  --border: #d3c9ba;
  --input: #d3c9ba;
  --ring: #94784f;
  --sidebar: #eee9e0;
  --sidebar-primary: #80633c;
  --sidebar-primary-foreground: #ffffff;
  --sidebar-accent: #e9dfcd;
  --sidebar-border: #d3c9ba;
  --sidebar-ring: #94784f;
}
.dark {
  --background: #242321;
  --foreground: #eee8dd;
  --card: #302d29;
  --card-foreground: #eee8dd;
  --popover: #302d29;
  --popover-foreground: #eee8dd;
  --primary: #c4ad83;
  --primary-foreground: #242321;
  --secondary: #3c3832;
  --muted: #3c3832;
  --muted-foreground: #b9b0a2;
  --accent: #494035;
  --accent-foreground: #f0dfc0;
  --border: #514a40;
  --input: #514a40;
  --ring: #c4ad83;
  --sidebar: #302d29;
  --sidebar-foreground: #eee8dd;
  --sidebar-primary: #c4ad83;
  --sidebar-primary-foreground: #242321;
  --sidebar-accent: #494035;
  --sidebar-accent-foreground: #f0dfc0;
  --sidebar-border: #514a40;
  --sidebar-ring: #c4ad83;
}
AZONE_CSS

export CI=1
bun install --frozen-lockfile
# Use upstream Turbo dependency graph: workspace exports resolve to dist/.
bun run check-types --filter=editor
bun run test --filter=editor
# Normal Next build is required for upstream smoke (next start and image optimizer).
PASCAL_PORTABLE_BUILD=0 bun run build --filter=editor
PASCAL_PORTABLE_BUILD=0 bun run --cwd apps/editor smoke
echo "Pascal build and server smoke passed; browser and GLB acceptance remain separate."
