<div align="center">

# Fachwerk

**Modular drawers for Multiboard – configured in your browser, printed without supports.**

[**▶ Open the generator**](https://gi7mo.github.io/fachwerk/) · [How it works](#how-it-works) · [Printing](#printing) · [Example files](examples/)

<a href="https://gi7mo.github.io/fachwerk/"><img src="docs/generator-light.png" alt="Fachwerk generator: a 2 × 2 × 4 module in the 3D preview, size sliders on the left, interior and print data on the right" width="900"></a>

</div>

---

Every Fachwerk module is a closed case that hangs on your Multiboard via Multiconnect and holds exactly one drawer. All sizes sit on one additive grid, so any mix of modules fills a wall without gaps – and every drawer takes Gridfinity bins.

Pick a size, see it in 3D, download print-ready STLs. No account, no install, no server: the whole generator runs in your browser.

## Highlights

|  |  |
|---|---|
| 🧱 **One grid for everything** | Width × 50 mm, height × 25 mm, depth in 42 mm Gridfinity cells. Up to 8 × 8 × 5 units. |
| 🗄️ **Gridfinity inside** | The drawer interior is sized for bins; a Gridfinity baseplate can be printed right into the drawer floor. |
| 🖨️ **Fits a 250 × 250 bed** | Parts that are too wide are placed diagonally or split into two pieces that slide together from above with a 45° dovetail. |
| 🚫 **No supports** | Case prints on its back, drawer on its floor. Overhangs ≤ 45°, elephant-foot chamfers built in, rounded bed corners against warping. |
| ✋ **Same pull on every size** | A hook pull at the bottom edge of the front – identical on the smallest and the largest drawer. |
| 🪶 **Light cases** | Top and floor panels are thinned between solid strips by default, or opened up as a 45° truss. |
| 🏷️ **Labels** | Printed clip-in labels for the front (one colour), or a sticker sheet for paper – many at once. |
| ✅ **Checked before you print** | Every build is verified: bed fit, interference open and closed, stop, detent force, filament per part. |

<img src="docs/generator-dark.png" alt="Dark theme: a 5 × 3 × 4 module with a split drawer front and truss panels; the print list shows the case placed diagonally on the bed" width="900">

## How it works

1. **Open the [generator](https://gi7mo.github.io/fachwerk/).** Start from a preset (small parts, standard, tall, wide tools, tool set) or drag the size sliders.
2. **Check the numbers.** The right panel shows the drawer interior, how many Gridfinity cells fit, which bin heights fit, how far the drawer pulls out, and how each part sits on the print bed.
3. **Set your printer.** Bed size and material (PLA by default, PETG; ABS/ASA only in an enclosure). Limits and fits follow from the profile.
4. **Download.** You get a zip with one STL per print part, already oriented for the bed, plus a short README with the settings. The link button copies a URL that reopens exactly this module.
5. **Print, hang, fill.** Slide the case onto your Multiconnect connectors, push in the drawer, add bins.

## Printing

| Setting | Value |
|---|---|
| Nozzle / layer | 0.4 mm / 0.2 mm |
| Walls | 3 |
| Top / bottom layers | 5 / 4 |
| Infill | 15 % gyroid |
| Supports | none |
| Material | PLA (default) or PETG |

The filament estimate in the generator is based on exactly these settings.

**Optional hardware:** two pairs of Ø 6 × 3 mm neodymium magnets per drawer, recommended from about 1 kg of contents or anywhere that moves. They drop into slots from above – no pressing, no glue.

**Split parts** (wide modules) are joined with a dovetail that slides in from above; gluing it is recommended.

## Example files

[`examples/`](examples/) has a ready-made 2 × 2 × 4 module (100 × 50 mm front, four cells deep) with light panels:

- [`FW_2x2x4_case.stl`](examples/FW_2x2x4_case.stl) – 100.0 × 51.0 × 179.0 mm, prints on its back plate
- [`FW_2x2x4_drawer.stl`](examples/FW_2x2x4_drawer.stl) – 97.5 × 187.1 × 47.0 mm, prints on its floor

For any other size, use the [generator](https://gi7mo.github.io/fachwerk/).

## Under the hood

The geometry is defined once, in Python. The same scripts run in the browser through Pyodide (WebAssembly Python) and are turned into meshes by Manifold; Three.js draws the preview. All dimensions and rules live in one place, and every build is checked against them before you can download it.

Status: system **v4.2**. The hook pull, labels and case panels are still being test-printed – expect small fit changes.

## Credits

- Label font: **Bangers** by Vernon Adams, [SIL Open Font License 1.1](https://gi7mo.github.io/fachwerk/py/OFL.txt) – shipped with the generator.
- Built on [Pyodide](https://pyodide.org), [Manifold](https://github.com/elalish/manifold) and [Three.js](https://threejs.org).
- Multiboard, Multiconnect and Gridfinity belong to their respective creators; Fachwerk is an independent design made to fit them.
