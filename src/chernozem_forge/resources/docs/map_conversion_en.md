# Map Conversion — help

This workspace combines file-format conversion with PBR map transformations. Every operation creates new files. Source files are preserved; an existing destination is never overwritten.

## 1. File format

1. Click **Choose images** and select one or more files.
2. Select TIFF, PNG, JPEG, BMP, WEBP or TGA in **Output format**.
3. Review the source, output name and status in the table.
4. Click **Convert selected images**.

This changes the image encoding/container, not the meaning of PBR channels. JPEG does not preserve alpha; use PNG, TIFF, WEBP or TGA for images that need transparency.

## 2. Roughness → Specular / Glossiness

Choose **Roughness → Specular / Glossiness**.

- Roughness is required.
- Base Color / Albedo and Metallic are optional, but must be supplied together.
- Without both optional maps, the converter uses dielectric F0 = 0.04.
- Output RGB stores Specular; Alpha stores Glossiness (inverted Roughness).

A PNG is created beside the source Roughness map with the `_specgloss` suffix.

## 3. Metallic / Roughness → Specular / Glossiness

Choose **Metallic + Base Color + Roughness → Specular / Glossiness** and provide all three maps. All dimensions must match.

Output RGB blends dielectric reflectance 0.04 and Base Color according to Metallic. Alpha stores `1 - Roughness`. The PNG is saved beside the Roughness map.

## 4. Specular / Glossiness → Metallic / Roughness

Choose **Specular / Glossiness → Metallic / Roughness (approx.)**. Provide an RGBA Specular/Glossiness map and a same-size Base Color/Albedo map.

The converter creates `_metallic.png` and `_roughness.png`. This is an **approximation**, not an exact inverse: Specular/Glossiness data does not uniquely determine Metallic. Review the result on the material in your target engine.

## 5. Normal Map: DirectX ↔ OpenGL

Choose **Normal Map · DirectX ↔ OpenGL**, select the normal map and choose source and target conventions.

When conventions differ, only the green Y channel is inverted. Red and alpha are preserved. A new PNG is created even when source and target conventions match.

## 6. Pack RGBA channels

Choose **Pack Detail / Mask Channels (RGBA)** and assign grayscale images to R, G, B and A. Some channels may be left empty:

| Channel | Default |
|---|---|
| R, G, B | Black (0) |
| A | White (255) |

All selected maps must have identical dimensions. Output is PNG. If no output path is specified, a file with the `_packed` suffix is created beside the first selected channel.

## 7. Engine profile

Select a profile in the top bar. The converter shows the profile's Normal convention, PBR workflow and Packed layout. These values inform defaults and channel labels; verify them against the import settings of the actual project.

## 8. Albedo + Alpha → RGBA

This operation is available with any active profile. Select an Albedo / Diffuse color image and a separate grayscale alpha mask. CHERNOZEM FORGE keeps Albedo in RGB and writes the mask into channel A. Both images must have identical dimensions.

When the **CRYENGINE** profile is active, choose the CryTIF preset intended for the subsequent texture compilation:

- `AlbedoWithOpacity` — alpha stores transparency for alpha blending.
- `AlbedoWithCoverage` — alpha is used for alpha testing / cutout.
- `AlbedoWithGenericAlpha` — generic alpha values.

The result is saved as PNG. The selected preset is not embedded in the PNG; select it separately in the CryTIF / Resource Compiler dialog when preparing the game texture.

## 9. CRYENGINE: Normal + Gloss → DDNA

This operation is available for the **CRYENGINE** profile. Select a tangent-space Normal Map and a separate grayscale Gloss map. In the output RGBA image, RGB contains the Normal Map and channel A contains Glossiness.

The result uses the `_ddna` suffix and is saved as PNG. This is an intermediate image, not a game-ready DDS. Use the CryTIF / Resource Compiler pipeline and the appropriate normal-with-gloss/smoothness-in-alpha preset to create the runtime texture.

Both operations create new files, preserve their sources, and never overwrite existing outputs.

## Safety and limitations

- Source files are not changed.
- Existing destination files are not overwritten.
- All maps used in one operation must have the same dimensions.
- Workflow conversion outputs are PNG.
- Specular/Glossiness → Metallic/Roughness is approximate.
- Validate representative results in the target engine before batch use.
