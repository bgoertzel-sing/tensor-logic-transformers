# Upper-bound ties (possible ties only: whether a tie would be the best fit is unknown without outcomes)

Each block: one target, the first source set with a splitting tie, and that set's ties. 'on' and 'off': value on the target.

## I, eligible only: NCT04360044, dronabinol + cannabidiol

Source sets with a splitting tie: 1 of 1. Example sources: rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen), off = 1 (adjunct in M01A), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+meloxicam: on = 1 gates (adjunct != naproxen), off = 1 (base = rizatriptan), unknown = 0

## I, eligible only: NCT04360044, cannabidiol + dronabinol

Source sets with a splitting tie: 1 of 1. Example sources: rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen), off = 1 (adjunct in M01A), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+meloxicam: on = 1 gates (adjunct != naproxen), off = 1 (base = rizatriptan), unknown = 0

## I, with unclear: NCT04360044, dronabinol + cannabidiol

Source sets with a splitting tie: 2 of 2. Example sources: rizatriptan+acetaminophen, rizatriptan+meloxicam, rizatriptan+naproxen, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+naproxen, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen), off = 1 (adjunct in M01A), unknown = 0

## I, with unclear: NCT04360044, cannabidiol + dronabinol

Source sets with a splitting tie: 2 of 2. Example sources: rizatriptan+acetaminophen, rizatriptan+meloxicam, rizatriptan+naproxen, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+naproxen, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen), off = 1 (adjunct in M01A), unknown = 0

## I, with unclear: NCT04384367, rizatriptan + naproxen

Source sets with a splitting tie: 2 of 2. Example sources: cannabidiol+dronabinol, rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on sumatriptan+naproxen: on = 1 gates (adjunct = naproxen), off = 1 (base = sumatriptan), unknown = 0

## D, eligible only: NCT00471952, rizatriptan + caffeine

Source sets with a splitting tie: 2 of 2. Example sources: cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (base in N02C and adjunct != acetaminophen), off = 2 (adjunct in M01A and base in N02C; adjunct in M01A and adjunct != ketorolac), unknown = 0

## D, eligible only: NCT01596166, metoclopramide + ketorolac

Source sets with a splitting tie: 2 of 2. Example sources: cannabidiol+dronabinol, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen and adjunct != dronabinol), off = 1 (base in N02C and adjunct != acetaminophen), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != caffeine and adjunct != dronabinol), off = 1 (base in N02C and adjunct != caffeine), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, sumatriptan+naproxen: on = 1 gates (adjunct != dronabinol and adjunct != meloxicam), off = 1 (base in N02C and adjunct != meloxicam), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != dronabinol), off = 1 (base in N02C), unknown = 0

## D, eligible only: NCT04360044, dronabinol + cannabidiol

Source sets with a splitting tie: 1 of 1. Example sources: metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen and adjunct != ketorolac), off = 1 (base in N02C and adjunct != acetaminophen), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != caffeine and adjunct != ketorolac), off = 1 (base in N02C and adjunct != caffeine), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != meloxicam), off = 1 (base in N02C and adjunct != meloxicam), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac), off = 1 (base in N02C), unknown = 0

## D, eligible only: NCT04360044, cannabidiol + dronabinol

Source sets with a splitting tie: 1 of 1. Example sources: metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen.

- fires on rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen and adjunct != ketorolac), off = 1 (base in N02C and adjunct != acetaminophen), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != caffeine and adjunct != ketorolac), off = 1 (base in N02C and adjunct != caffeine), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != meloxicam), off = 1 (base in N02C and adjunct != meloxicam), unknown = 0
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac), off = 1 (base in N02C), unknown = 0

## D, with unclear: NCT00471952, rizatriptan + caffeine

Source sets with a splitting tie: 66 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (base = rizatriptan and adjunct != acetaminophen), off = 1 (adjunct in M01A and base = rizatriptan), unknown = 0
- fires on rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (base in N02C and adjunct != acetaminophen), off = 2 (adjunct in M01A and base in N02C; adjunct in M01A and adjunct != ketorolac), unknown = 0

## D, with unclear: NCT01596166, metoclopramide + ketorolac

Source sets with a splitting tie: 56 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (adjunct in M01A and adjunct != naproxen), off = 1 (adjunct in M01A and base = rizatriptan), unknown = 0

## D, with unclear: NCT04360044, dronabinol + cannabidiol

Source sets with a splitting tie: 24 of 36. Example sources: almotriptan+aceclofenac, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != aceclofenac and adjunct != ketorolac), off = 1 (base in N02C and adjunct != aceclofenac), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen and adjunct != ketorolac), off = 1 (base in N02C and adjunct != acetaminophen), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != caffeine and adjunct != ketorolac), off = 1 (base in N02C and adjunct != caffeine), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != meloxicam), off = 1 (base in N02C and adjunct != meloxicam), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (adjunct != ketorolac and adjunct != naproxen), off = 1 (base in N02C and adjunct != naproxen), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != rofecoxib), off = 1 (base in N02C and adjunct != rofecoxib), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != tolfenamic acid), off = 1 (base in N02C and adjunct != tolfenamic acid), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac), off = 1 (base in N02C), unknown = 0

## D, with unclear: NCT04360044, cannabidiol + dronabinol

Source sets with a splitting tie: 24 of 36. Example sources: almotriptan+aceclofenac, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != aceclofenac and adjunct != ketorolac), off = 1 (base in N02C and adjunct != aceclofenac), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != acetaminophen and adjunct != ketorolac), off = 1 (base in N02C and adjunct != acetaminophen), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != caffeine and adjunct != ketorolac), off = 1 (base in N02C and adjunct != caffeine), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != meloxicam), off = 1 (base in N02C and adjunct != meloxicam), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (adjunct != ketorolac and adjunct != naproxen), off = 1 (base in N02C and adjunct != naproxen), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != rofecoxib), off = 1 (base in N02C and adjunct != rofecoxib), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac and adjunct != tolfenamic acid), off = 1 (base in N02C and adjunct != tolfenamic acid), unknown = 0
- fires on almotriptan+aceclofenac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct != ketorolac), off = 1 (base in N02C), unknown = 0

## D, with unclear: NCT01814189, sumatriptan + promethazine

Source sets with a splitting tie: 30 of 36. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (base in N02C and adjunct != naproxen), off = 1 (base = rizatriptan and adjunct != naproxen), unknown = 0

## D, with unclear: NCT04384367, rizatriptan + naproxen

Source sets with a splitting tie: 18 of 36. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on sumatriptan+naproxen: on = 1 gates (adjunct = naproxen), off = 1 (base = sumatriptan), unknown = 0

## D, with unclear: PMID 35670115, metoclopramide + ketorolac

Source sets with a splitting tie: 56 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (adjunct in M01A and adjunct != naproxen), off = 1 (adjunct in M01A and base = rizatriptan), unknown = 0

## D, with unclear: PMID 41100185, unknown + bupivacaine

Source sets with a splitting tie: 72 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 0 gates (), off = 0 (), unknown = 2
- fires on metoclopramide+ketorolac: on = 0 gates (), off = 1 (adjunct = ketorolac), unknown = 2
- fires on cannabidiol+dronabinol: on = 0 gates (), off = 2 (adjunct in A04A; adjunct = dronabinol), unknown = 2
- fires on aceclofenac+almotriptan: on = 0 gates (), off = 2 (adjunct in N02C; adjunct = almotriptan), unknown = 2

## D, with unclear: NCT00758836, telcagepant + ibuprofen

Source sets with a splitting tie: 72 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen: on = 1 gates (adjunct in M01A and adjunct != ketorolac), off = 0 (), unknown = 1
- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 0 gates (), off = 1 (base = rizatriptan and adjunct != naproxen), unknown = 1
- fires on metoclopramide+ketorolac: on = 0 gates (), off = 2 (adjunct = ketorolac; base = metoclopramide), unknown = 1
- fires on cannabidiol+dronabinol: on = 0 gates (), off = 3 (adjunct in A04A; adjunct = dronabinol; base = cannabidiol), unknown = 1
- fires on aceclofenac+almotriptan: on = 0 gates (), off = 3 (adjunct in N02C; adjunct = almotriptan; base = aceclofenac), unknown = 1

## D, with unclear: NCT00758836, telcagepant + acetaminophen

Source sets with a splitting tie: 72 of 72. Example sources: aceclofenac+almotriptan, cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 0 gates (), off = 1 (base = rizatriptan and adjunct != naproxen), unknown = 1
- fires on metoclopramide+ketorolac: on = 0 gates (), off = 2 (adjunct = ketorolac; base = metoclopramide), unknown = 1
- fires on cannabidiol+dronabinol: on = 0 gates (), off = 3 (adjunct in A04A; adjunct = dronabinol; base = cannabidiol), unknown = 1
- fires on aceclofenac+almotriptan: on = 0 gates (), off = 3 (adjunct in N02C; adjunct = almotriptan; base = aceclofenac), unknown = 1

## D, with unclear: PMID 18644036, almotriptan + aceclofenac

Source sets with a splitting tie: 6 of 24. Example sources: cannabidiol+dronabinol, metoclopramide+ketorolac, rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+naproxen, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid, sumatriptan+naproxen.

- fires on rizatriptan+acetaminophen, rizatriptan+caffeine, rizatriptan+meloxicam, rizatriptan+rofecoxib, rizatriptan+tolfenamic acid: on = 1 gates (base in N02C and adjunct != naproxen), off = 1 (base = rizatriptan and adjunct != naproxen), unknown = 0
