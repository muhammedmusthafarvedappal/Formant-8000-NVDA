"""Stand-ins for the NVDA modules, so the driver can be exercised outside NVDA."""
import sys
import types


class _Notifier(object):
    def __init__(self, name):
        self.name = name
        self.calls = []

    def notify(self, **kwargs):
        self.calls.append(kwargs)


synthIndexReached = _Notifier("index")
synthDoneSpeaking = _Notifier("done")


class VoiceInfo(object):
    def __init__(self, id, displayName, language=None):
        self.id = id
        self.displayName = displayName
        self.language = language


class _Setting(object):
    def __init__(self, id, **kw):
        self.id = id
        self.defaultVal = kw.get("defaultVal", 50)


def _make_property(name):
    def getter(self):
        return getattr(self, "_get_" + name)()

    def setter(self, value):
        getattr(self, "_set_" + name)(value)
    return property(getter, setter)


class SynthDriver(object):
    VoiceSetting = staticmethod(lambda: _Setting("voice"))
    RateSetting = staticmethod(lambda: _Setting("rate"))
    PitchSetting = staticmethod(lambda: _Setting("pitch"))
    VolumeSetting = staticmethod(lambda: _Setting("volume"))
    InflectionSetting = staticmethod(lambda: _Setting("inflection"))

    voice = _make_property("voice")
    rate = _make_property("rate")
    pitch = _make_property("pitch")
    volume = _make_property("volume")
    inflection = _make_property("inflection")
    language = _make_property("language")

    def __init__(self):
        pass

    @property
    def availableVoices(self):
        if not hasattr(self, "_availableVoices"):
            self._availableVoices = self._getAvailableVoices()
        return self._availableVoices


class _Cmd(object):
    def __init__(self, **kw):
        self.__dict__.update(kw)


class IndexCommand(_Cmd):
    def __init__(self, index):
        self.index = index


class CharacterModeCommand(_Cmd):
    def __init__(self, state):
        self.state = state


class BreakCommand(_Cmd):
    def __init__(self, time):
        self.time = time


class _WavePlayer(object):
    fed = 0
    instances = []

    def __init__(self, channels, samplesPerSec, bitsPerSample):
        self.channels = channels
        self.samplesPerSec = samplesPerSec
        self.bitsPerSample = bitsPerSample
        self.data = []
        _WavePlayer.instances.append(self)

    def feed(self, data, size=None, onDone=None):
        self.data.append(data)
        if onDone is not None:
            onDone()

    def idle(self):
        pass

    def stop(self):
        pass

    def pause(self, switch):
        pass

    def close(self):
        pass


def install():
    nvwave = types.ModuleType("nvwave")
    nvwave.WavePlayer = _WavePlayer
    sys.modules["nvwave"] = nvwave

    logHandler = types.ModuleType("logHandler")

    class _Log(object):
        def debug(self, *a, **k):
            pass

        def info(self, *a, **k):
            pass

        def warning(self, *a, **k):
            pass

        def exception(self, *a, **k):
            print("LOG EXCEPTION", a)

    logHandler.log = _Log()
    sys.modules["logHandler"] = logHandler

    sdh = types.ModuleType("synthDriverHandler")
    sdh.SynthDriver = SynthDriver
    sdh.VoiceInfo = VoiceInfo
    sdh.synthIndexReached = synthIndexReached
    sdh.synthDoneSpeaking = synthDoneSpeaking
    sys.modules["synthDriverHandler"] = sdh

    speech_pkg = types.ModuleType("speech")
    speech_pkg.__path__ = []
    commands = types.ModuleType("speech.commands")
    commands.IndexCommand = IndexCommand
    commands.CharacterModeCommand = CharacterModeCommand
    commands.BreakCommand = BreakCommand
    speech_pkg.commands = commands
    sys.modules["speech"] = speech_pkg
    sys.modules["speech.commands"] = commands
