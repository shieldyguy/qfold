# JMG4 case: files for a Komacut quote (2026-12-06)

Four STEP files, two parts in two metals. Each is one formed sheet metal part, no hardware in the solid.
Quote every line in Mexico and in China. Get a price only: do not order or pay.

| File | Part | Material | Thickness | Inside bend radius | Bends | Finish | Quantities |
|---|---|---|---|---|---|---|---|
| `jmg4_steel_1.5mm_top.step` | top | Cold rolled steel (A366 in Mexico; the nearest grade in China) | 1.5 mm (0.059 in, 16 gauge) | 1.6 mm | 2 | Black powder coat, matte | 1, 10, 20, 100 |
| `jmg4_steel_1.5mm_bottom.step` | bottom | Cold rolled steel, as above | 1.5 mm (0.059 in, 16 gauge) | 1.6 mm | 7 | Black powder coat, matte | 1, 10, 20, 100 |
| `jmg4_al5052_2.0mm_top.step` | top | Aluminum 5052-H32 | 2.0 mm (0.080 in) | 2.0 mm | 2 | Black anodize, matte | 1, 10, 20, 100 |
| `jmg4_al5052_2.0mm_bottom.step` | bottom | Aluminum 5052-H32 | 2.0 mm (0.080 in) | 2.0 mm | 7 | Black anodize, matte | 1, 10, 20, 100 |

One case is one top and one bottom of the same metal.

## Also price, if the quote screen offers it

- Each part with no finish, to see what the finish costs.
- The aluminium parts in black powder coat, to compare with anodize.
- Laser engraving on the top's outside face (the instrument's lettering, about 60 short labels 3 to 4 mm tall).
  If the screen cannot price that, write down what it does offer for marking and what it asks for.

## What to write down

For each file, location and quantity: unit price, finish as a separate line if shown, lead time, freight to the US,
and every DFM warning word for word.

## About the parts

- Flat sizes: top about 625 x 399 mm, bottom about 543 x 482 mm.
- The bottom has 26 holes for press-in M3 hardware (10 standoffs in 4.22 mm holes, 6 nuts in 4.22 mm holes, 10 studs
  in 3.0 mm holes). Hardware is not part of this quote; note whether the screen offers press-in hardware and its price.
- No cut threads, no countersinks, no welding.
- Both builds pass qfold's 72 checks. They come from ldsp-sketches at 782728e (branch domestic-quotes, case.py trials):
  the steel build uses SendCutSend's mild steel 0.059 in bend table, the aluminium build a 2.0 mm radius to meet
  Komacut's published rule that the inside radius is at least the thickness.
