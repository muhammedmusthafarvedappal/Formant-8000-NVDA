# MEA8000 NVDA synthesizer driver
# Copyright (C) 2026 Muhammed Musthafa R V Edappal
# Licensed under the GNU General Public License, version 2 or later.

"""NVDA speech driver for the Philips / Mullard MEA 8000 voice synthesizer.

The chip is emulated in pure Python (see engine.py).  Everything the chip
needs - four-byte frames - is generated from a phoneme inventory fed by the
CMU pronouncing dictionary.
"""

import queue
import threading
from collections import OrderedDict

import nvwave
from logHandler import log
from synthDriverHandler import (
	SynthDriver as BaseSynthDriver,
	VoiceInfo,
	synthIndexReached,
	synthDoneSpeaking,
)
from autoSettingsUtils.driverSetting import NumericDriverSetting
from speech.commands import (
	IndexCommand,
	CharacterModeCommand,
	BreakCommand,
)

from . import speech
from . import textproc


class SynthDriver(BaseSynthDriver):
	name = "mea8000"
	description = "Formant 8000 (Philips/Mullard MEA8000)"

	supportedSettings = (
		BaseSynthDriver.VoiceSetting(),
		NumericDriverSetting("rate", "&Rate", minVal=0, maxVal=100, defaultVal=50, availableInSettingsRing=True),
		NumericDriverSetting("pitch", "&Pitch", minVal=0, maxVal=100, defaultVal=50, availableInSettingsRing=True),
		NumericDriverSetting(
			"inflection", "&Inflection", minVal=0, maxVal=100, defaultVal=50, availableInSettingsRing=True
		),
		NumericDriverSetting(
			"volume", "&Volume", minVal=0, maxVal=100, defaultVal=100, availableInSettingsRing=True
		),
	)
	supportedCommands = {IndexCommand, CharacterModeCommand, BreakCommand}
	supportedNotifications = {synthIndexReached, synthDoneSpeaking}

	SAMPLE_RATE = 22050

	# NVDA reads a synthesizer's settings before the constructor finishes, so
	# the values live on the class and the engine is started lazily.
	_synth = None
	_player = None
	_queue = None
	_worker = None
	_generation = 0
	_voice = "male"
	_rate = 50
	_pitch = 50
	_inflection = 50
	_volume = 100

	def __init__(self):
		super().__init__()
		self._start()

	def _init(self):
		# Older NVDA calls this itself; _start is a no-op the second time.
		self._start()

	def _start(self):
		if self._synth is not None:
			return
		synth = speech.Synthesizer(sample_rate=self.SAMPLE_RATE)
		synth.set_voice(self._voice)
		synth.set_rate(int(self._rate))
		synth.set_pitch(int(self._pitch))
		synth.set_inflection(int(self._inflection))
		synth.set_volume(int(self._volume))
		self._synth = synth
		self._player = nvwave.WavePlayer(
			channels=1,
			samplesPerSec=self.SAMPLE_RATE,
			bitsPerSample=16,
		)
		# The dictionary is loaded before the first utterance rather than in the
		# background, so no early sentence is spoken with half a vocabulary.
		self._preload()
		self._queue = queue.Queue()
		self._worker = threading.Thread(target=self._loop, daemon=True)
		self._worker.start()

	@classmethod
	def check(cls):
		return True

	def _preload(self):
		try:
			self._synth.lexicon.load()
		except Exception:
			log.exception("MEA8000: could not load the pronunciation dictionary")

	# --- voices ---------------------------------------------------------
	@classmethod
	def _get_availableVoices(cls):
		voices = OrderedDict()
		for vid, (display, f0, scale) in speech.VOICES.items():
			voices[vid] = VoiceInfo(vid, display, language="en")
		return voices

	def _get_voice(self):
		return self._voice

	def _set_voice(self, value):
		if value is None:
			return
		if value not in speech.VOICES:
			value = "male"
		self._voice = value
		if self._synth is not None:
			self._synth.set_voice(value)

	def _get_language(self):
		return "en"

	# --- settings -------------------------------------------------------
	def _get_rate(self):
		return self._rate

	def _set_rate(self, value):
		if value is None:
			return
		self._rate = max(0, min(100, int(value)))
		if self._synth is not None:
			self._synth.set_rate(int(self._rate))

	def _get_pitch(self):
		return self._pitch

	def _set_pitch(self, value):
		if value is None:
			return
		self._pitch = max(0, min(100, int(value)))
		if self._synth is not None:
			self._synth.set_pitch(int(self._pitch))

	def _get_inflection(self):
		return self._inflection

	def _set_inflection(self, value):
		if value is None:
			return
		self._inflection = max(0, min(100, int(value)))
		if self._synth is not None:
			self._synth.set_inflection(int(self._inflection))

	def _get_volume(self):
		return self._volume

	def _set_volume(self, value):
		if value is None:
			return
		self._volume = max(0, min(100, int(value)))
		if self._synth is not None:
			self._synth.set_volume(int(self._volume))

	# --- speech ---------------------------------------------------------
	def speak(self, speechSequence):
		self._start()
		chunks = self._build_chunks(speechSequence)
		if not chunks:
			return
		self._generation += 1
		self._queue.put((self._generation, chunks))

	def _build_chunks(self, speechSequence):
		"""Split the sequence at index marks; each chunk becomes one utterance."""
		chunks = []
		tokens = []
		characterMode = False
		pendingIndex = None
		tail = ""

		def flush(index):
			nonlocal tokens, tail
			if tokens:
				chunks.append((tokens, index, tail.rstrip().endswith("?")))
			tokens = []
			tail = ""

		for item in speechSequence:
			if isinstance(item, str):
				if characterMode:
					self._spell(item, tokens)
				else:
					tail = item
					tokens.extend(self._synth.tokens(item))
			elif isinstance(item, IndexCommand):
				flush(pendingIndex)
				pendingIndex = item.index
			elif isinstance(item, CharacterModeCommand):
				characterMode = item.state
			elif isinstance(item, BreakCommand):
				tokens.append(("p", item.time))
			else:
				log.debug("MEA8000: ignoring speech command %r" % (item,))
		flush(pendingIndex)
		return chunks

	@staticmethod
	def _spell(char, tokens):
		"""Add the spoken form of a single character to the token list."""
		upper = char.upper()
		if upper in speech.LETTER_NAMES:
			tokens.append(("ph", [(p, 0) for p in speech.LETTER_NAMES[upper]]))
			return
		name = speech.CHARACTER_NAMES.get(char)
		if name:
			tokens.extend(textproc.tokenize(name))
			return
		if char.strip():
			tokens.extend(textproc.tokenize(char))

	def _loop(self):
		"""One worker, so utterances never interleave on the audio device."""
		while True:
			item = self._queue.get()
			if item is None:
				return
			generation, chunks = item
			if generation != self._generation:
				continue
			try:
				self._render(generation, chunks)
			except Exception:
				log.exception("MEA8000: speech failed")

	def _render(self, generation, chunks):
		lastChunk = len(chunks) - 1
		for position, (tokens, index, question) in enumerate(chunks):
			if generation != self._generation:
				return
			finish = position == lastChunk
			last = None
			try:
				for pcm in self._synth.blocks(tokens, question):
					if generation != self._generation:
						return
					if last is not None:
						self._player.feed(last)
					last = pcm
			except Exception:
				# One bad chunk must never swallow the rest of the utterance.
				log.exception("MEA8000: could not render one part of the speech")
				self._chunkDone(generation, index, finish)
				continue
			# The end of speech is reported when the audio has played, not when
			# it is queued, and only once, after the final chunk.
			if last is not None:
				self._player.feed(
					last,
					onDone=lambda i=index, f=finish, g=generation: self._chunkDone(g, i, f),
				)
			else:
				self._chunkDone(generation, index, finish)

	def _chunkDone(self, generation, index, finish):
		if generation != self._generation:
			return
		if index is not None:
			synthIndexReached.notify(synth=self, index=index)
		if finish:
			synthDoneSpeaking.notify(synth=self)

	def cancel(self):
		self._generation += 1
		if self._queue is not None:
			while True:
				try:
					self._queue.get_nowait()
				except queue.Empty:
					break
		if self._player is not None:
			self._player.stop()

	def pause(self, switch):
		if self._player is None:
			return
		if switch:
			self._player.pause()
		else:
			self._player.resume()

	def terminate(self):
		self._generation += 1
		if self._queue is not None:
			self._queue.put(None)
		try:
			if self._player is not None:
				self._player.close()
		except Exception:
			pass
