"""V2 controllers package.

Each controller owns the translation from MochiState to a concrete
side-effect (face rendering, audio playback, etc.). Controllers depend
on state, never the other way round, so state remains the only place
where intent is recorded.
"""
