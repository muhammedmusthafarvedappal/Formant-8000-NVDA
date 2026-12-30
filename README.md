Formant 8000 - MEA8000 formant synthesizer for NVDA
==================================================

An NVDA speech synthesizer that models the Philips / Mullard MEA 8000, a
formant voice chip from 1981, in pure Python, with a text-to-phoneme front
end built on the CMU pronouncing dictionary.

Contents of this archive
------------------------

  mea8000-0.1.nvda-addon    the installable add-on
  mea8000-0.1-source.zip    the full source: engine, tools, documentation
  SHA256SUMS                checksums of the two files above

Install the .nvda-addon with NVDA running (open the file, or use NVDA menu,
Tools, Add-on store, Install from file), then pick "Formant 8000" in the
synthesizer dialog (NVDA+control+s).

The add-on has not been run inside NVDA yet. The chip model, the phoneme
compiler and the pronunciation front end are tested outside the screen
reader; the driver is written against NVDA's synthesizer API but nobody has
installed it and listened.

Demo files
----------

 01-hello       the voice introducing itself
 02-history     the chip's history, 1981 to 1985
 03-reading     a paragraph of prose
 04-numbers     years, decimals, percentages and money
 05-vocabulary  a list of words with varied phonetics
 06-spelling    letters spoken one by one
 07-fast        the same sentence at rate 85
 08-slow-low    the same sentence at rate 28, low pitch, deep voice
 09-limits      what the chip cannot do, in its own words

What it is
----------

The MEA 8000 is a formant synthesizer with no memory of its own: a host sends
an initial pitch and then four-byte frames, and the chip filters a sawtooth or
noise source through four cascaded resonators. Each frame sets three formant
frequencies, four bandwidths, an amplitude, a pitch slope of -15 to +15 Hz per
8 ms or the noise source, and a frame length of 8, 16, 32 or 64 ms. Every
parameter is interpolated linearly across the frame.

The engine is a port of MAME's mea8000.cpp (BSD-3-Clause, Antoine Mine',
2006). The phoneme inventory, the letter-to-sound rules and the NVDA driver
were written for this add-on. See NOTICE.txt for the full credits and
licences.

Limits worth knowing
--------------------

  * the first formant stops at 1047 Hz and the second starts at 440 Hz
  * formant 3 has eight values; each bandwidth is 726, 309, 125 or 50 Hz
  * sibilants are weak: the highest resonance is 3500 Hz
  * a frame is voiced or noise, never both, so voiced fricatives lose half
    of themselves

Coverage: 126,052 dictionary entries; 98.8% of word tokens in "Pride and
Prejudice" are in the dictionary. The letter-to-sound rules used for the rest
reproduce a whole dictionary pronunciation exactly for about 19% of a random
sample of words, with a mean per-phoneme error rate of 0.28.
