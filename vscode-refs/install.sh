#!/bin/sh
# Packs this folder as a .vsix and installs it into VS Code, replacing an earlier install:
# sh vscode-refs/install.sh, then reload the VS Code window. A .vsix is a zip with the extension in
# extension/ and a manifest beside it.
set -e
here=$(cd "$(dirname "$0")" && pwd)
version=$(node -p "require('$here/package.json').version")
out=$(mktemp -d)
mkdir "$out/extension"
cp "$here/package.json" "$here/extension.js" "$here/refs.js" "$here/README.md" "$out/extension/"
cat > "$out/extension.vsixmanifest" <<XML
<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="phased-refs" Version="$version" Publisher="local" />
    <DisplayName>Phased refs</DisplayName>
    <Description xml:space="preserve">From a ref to its file, and from a file to the files naming it.</Description>
    <Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.80.0" /></Properties>
  </Metadata>
  <Installation><InstallationTarget Id="Microsoft.VisualStudio.Code" /></Installation>
  <Dependencies />
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true" />
  </Assets>
</PackageManifest>
XML
cat > "$out/[Content_Types].xml" <<XML
<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension=".json" ContentType="application/json" />
  <Default Extension=".js" ContentType="application/javascript" />
  <Default Extension=".md" ContentType="text/markdown" />
  <Default Extension=".vsixmanifest" ContentType="text/xml" />
</Types>
XML
(cd "$out" && zip -qr phased-refs.vsix "[Content_Types].xml" extension.vsixmanifest extension)
code --install-extension "$out/phased-refs.vsix" --force
