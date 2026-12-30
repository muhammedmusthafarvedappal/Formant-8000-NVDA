# MEA8000 NVDA synthesizer driver
# Copyright (C) 2026 Muhammed Musthafa R V Edappal
# Licensed under the GNU General Public License, version 2 or later.

"""NVDA speech driver for the Philips / Mullard MEA 8000 voice synthesizer.

The chip is emulated in pure Python (engine.py); four-byte frames are
generated from a phoneme inventory fed by the CMU pronouncing dictionary.

Importing the engine on its own does not need NVDA, which keeps the speech
code testable outside the screen reader.
"""

try:
	from .driver import SynthDriver
except ModuleNotFoundError as _e:  # running outside NVDA
	if _e.name not in ("nvwave", "synthDriverHandler", "logHandler", "speech",
			"speech.commands", "config", "globalVars", "extensionPoints"):
		raise
	SynthDriver = None
